"""
Hybrydowy System Rekomendacji - Apache Spark FP-Growth + PrefixSpan
Bazowane na notebookach: RegulyAsocjacyjneSpark.ipynb + RegulySekwencyjne.ipynb
"""
from pyspark.sql import SparkSession
from pyspark.ml.fpm import FPGrowth, PrefixSpan
from pyspark.sql.functions import (
    collect_list, array_distinct, col, size, struct,
    sort_array, expr, when, lit, split, trim, explode,
    row_number, monotonically_increasing_id
)
from pyspark import StorageLevel
from typing import List, Dict, Optional
import os


class HybridRecommendationEngine:
    """
    Hybrydowy silnik rekomendacji łączący:
    - FP-Growth: współwystępowanie produktów (co kupują RAZEM)
    - PrefixSpan: sekwencje czasowe (co kupują NASTĘPNIE)
    """
    
    def __init__(self, data_path: str, min_support: float = 0.001, min_confidence: float = 0.1):
        self.data_path = data_path
        self.min_support = min_support
        self.min_confidence = min_confidence
        
        # Spark
        self.spark = None
        
        # FP-Growth
        self.fpgrowth_model = None
        self.transactions_df = None
        self.fpgrowth_rules_df = None
        
        # PrefixSpan
        self.prefixspan_model = None
        self.sequences_df = None
        self.sequential_patterns_df = None
        
        # Hybrid
        self.hybrid_rules_df = None
        
        # Meta
        self.product_counts = {}
        self.all_products = []
        
        # Cache
        self._rules_cache = None
        
    def _start_spark(self):
        """Uruchom Apache Spark z optymalizacjami"""
        if self.spark is None:
            print("[Spark] 🚀 Inicjalizacja Apache Spark...")
            self.spark = SparkSession.builder \
                .appName("FreshMart-Hybrid-Recommendations") \
                .master("local[*]") \
                .config("spark.driver.memory", "3g") \
                .config("spark.executor.memory", "3g") \
                .config("spark.sql.shuffle.partitions", "4") \
                .config("spark.sql.adaptive.enabled", "true") \
                .config("spark.sql.adaptive.coalescePartitions.enabled", "true") \
                .getOrCreate()
            self.spark.sparkContext.setLogLevel("WARN")
            print("[Spark] ✅ SparkSession gotowa")
        return self.spark
        
    def load_data(self) -> bool:
        """Wczytaj dane i przygotuj je dla FP-Growth (oraz PrefixSpan, jeśli są daty)."""
        try:
            if not os.path.exists(self.data_path):
                print(f"[Spark] ❌ Brak pliku: {self.data_path}")
                return False

            self._start_spark()
            print(f"[Spark] 📂 Wczytywanie: {self.data_path}")

            file_name = os.path.basename(self.data_path).lower()
            is_market_basket = "market_basket_optimisation" in file_name

            if is_market_basket:
                print("[Spark] 📊 Wykryto format Market_Basket_Optimisation (1 wiersz = 1 koszyk)")
                from pyspark.sql.window import Window

                raw_text_df = self.spark.read.text(self.data_path)
                indexed_df = raw_text_df.filter(col("value").isNotNull() & (trim(col("value")) != "")) \
                    .withColumn("transaction_id", row_number().over(Window.orderBy(monotonically_increasing_id())))

                exploded_df = indexed_df \
                    .withColumn("raw_item", explode(split(col("value"), ","))) \
                    .withColumn("item", trim(col("raw_item"))) \
                    .filter(col("item") != "")

                self.transactions_df = exploded_df.groupBy("transaction_id") \
                    .agg(array_distinct(collect_list("item")).alias("items")) \
                    .repartition(4) \
                    .cache()

                trans_count = self.transactions_df.count()
                print(f"[Spark] Transakcji: {trans_count}")

                # Brak osi czasu w tym zbiorze -> PrefixSpan pomijamy
                self.sequences_df = None
                print("[Spark] ⚠️ Brak dat - PrefixSpan pominięty dla tego datasetu")

                products_df = self.transactions_df \
                    .select(explode(col("items")).alias("product")) \
                    .groupBy("product").count() \
                    .orderBy(col("count").desc())
                self.product_counts = {row["product"]: row["count"] for row in products_df.collect()}
                self.all_products = list(self.product_counts.keys())
                print(f"[Spark] Produktów: {len(self.all_products)}")
                return True

            # Domyślnie: format Groceries_dataset.csv (kolumnowy z datą)
            df = self.spark.read \
                .option("header", True) \
                .option("inferSchema", True) \
                .csv(self.data_path)

            df.persist(StorageLevel.MEMORY_AND_DISK)
            row_count = df.count()
            print(f"[Spark] Wierszy: {row_count}")

            if "itemDescription" in df.columns and "Date" in df.columns:
                product_col = "itemDescription"
                transaction_col = "Member_number"
                date_col = "Date"
            elif "Product" in df.columns:
                product_col = "Product"
                transaction_col = "Transaction"
                date_col = "Date" if "Date" in df.columns else None
            else:
                print(f"[Spark] ❌ Nieznany format: {df.columns}")
                df.unpersist()
                return False

            print("[Spark] 📦 Grupowanie dla FP-Growth...")
            self.transactions_df = df.groupBy(transaction_col) \
                .agg(array_distinct(collect_list(product_col)).alias("items")) \
                .repartition(4) \
                .cache()

            trans_count = self.transactions_df.count()
            print(f"[Spark] Transakcji: {trans_count}")

            if date_col:
                print("[Spark] ⏱️ Tworzenie sekwencji dla PrefixSpan...")
                daily_basket = df.groupBy(transaction_col, date_col) \
                    .agg(collect_list(product_col).alias("basket"))

                sequence_temp = daily_basket.groupBy(transaction_col) \
                    .agg(sort_array(collect_list(struct(date_col, "basket"))).alias("tmp"))

                self.sequences_df = sequence_temp.select(
                    col(transaction_col),
                    expr("transform(tmp, x -> x.basket)").alias("sequence")
                ).cache()

                seq_count = self.sequences_df.count()
                print(f"[Spark] Sekwencji: {seq_count}")
            else:
                print("[Spark] ⚠️ Brak kolumny Date - PrefixSpan niedostępny")
                self.sequences_df = None

            products_df = df.groupBy(product_col).count().orderBy(col("count").desc())
            self.product_counts = {row[product_col]: row["count"] for row in products_df.collect()}
            self.all_products = list(self.product_counts.keys())
            print(f"[Spark] Produktów: {len(self.all_products)}")

            df.unpersist()
            return True

        except Exception as e:
            print(f"[Spark] ❌ Błąd: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def fit(self, min_support: Optional[float] = None, min_confidence: Optional[float] = None) -> bool:
        """Trenuj oba modele: FP-Growth + PrefixSpan"""
        try:
            if self.transactions_df is None:
                print("[Spark] ❌ Brak danych")
                return False
                
            if min_support is not None:
                self.min_support = min_support
            if min_confidence is not None:
                self.min_confidence = min_confidence
            
            print(f"[Spark] 🎯 Trenowanie hybrydowego modelu...")
            print(f"[Spark]    minSupport={self.min_support}, minConfidence={self.min_confidence}")
            
            # === 1. FP-GROWTH (współwystępowanie) ===
            print("[Spark] 📊 FP-Growth...")
            fpGrowth = FPGrowth(
                itemsCol="items",
                minSupport=self.min_support,
                minConfidence=self.min_confidence
            )
            
            self.fpgrowth_model = fpGrowth.fit(self.transactions_df)
            self.fpgrowth_rules_df = self.fpgrowth_model.associationRules
            
            # OPTYMALIZACJA: Cache reguł
            self.fpgrowth_rules_df.cache()
            fpgrowth_rules_count = self.fpgrowth_rules_df.count()  # Trigger
            print(f"[Spark] ✅ FP-Growth: {fpgrowth_rules_count} reguł")
            
            # === 2. PREFIXSPAN (sekwencje) ===
            if self.sequences_df is not None:
                print("[Spark] ⏱️ PrefixSpan...")
                prefixSpan = PrefixSpan(
                    minSupport=self.min_support,
                    maxPatternLength=4,  # Max długość sekwencji
                    maxLocalProjDBSize=32000000
                )
                
                # Znajdź częste sekwencje
                self.sequential_patterns_df = prefixSpan.findFrequentSequentialPatterns(self.sequences_df)
                
                # OPTYMALIZACJA: Cache wzorców
                self.sequential_patterns_df.cache()
                seq_patterns_count = self.sequential_patterns_df.count()  # Trigger
                print(f"[Spark] ✅ PrefixSpan: {seq_patterns_count} wzorców")
            else:
                print("[Spark] ⚠️ PrefixSpan pominięty (brak dat)")
                self.sequential_patterns_df = None
            
            # === 3. HYBRYDOWE REGUŁY (łączenie obu) ===
            print("[Spark] 🔗 Tworzenie hybrydowych reguł...")
            self._create_hybrid_rules()
            
            # Wyczyść cache
            self._rules_cache = None
            
            print(f"[Spark] ✅ Model gotowy!")
            return True
            
        except Exception as e:
            print(f"[Spark] ❌ Błąd: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _create_hybrid_rules(self):
        """Połącz reguły z FP-Growth i PrefixSpan w jeden ranking"""
        # Start z regułami FP-Growth
        self.hybrid_rules_df = self.fpgrowth_rules_df.select(
            col("antecedent"),
            col("consequent"),
            col("confidence"),
            col("lift"),
            lit(1.0).alias("seq_boost")  # Domyślnie brak sekwencyjnego boosta
        )
        
        # Jeśli mamy PrefixSpan, dodaj seq_boost
        if self.sequential_patterns_df is not None:
            # Dla każdej reguły X->Y, sprawdź czy istnieje sekwencja [X,Y]
            # i zwiększ jej wagę (seq_boost) na podstawie częstości
            
            # Normalizuj częstości sekwencji do 1-2 range
            max_freq = self.sequential_patterns_df.agg({"freq": "max"}).collect()[0][0]
            
            seq_boost_df = self.sequential_patterns_df \
                .filter(size(col("sequence")) == 2) \
                .select(
                    col("sequence")[0].alias("seq_first"),
                    col("sequence")[1].alias("seq_second"),
                    (1.0 + col("freq") / max_freq).alias("seq_boost")
                )
            
            # Join z FP-Growth rules
            self.hybrid_rules_df = self.fpgrowth_rules_df.alias("fp") \
                .join(
                    seq_boost_df.alias("seq"),
                    (col("fp.antecedent") == col("seq.seq_first")) & 
                    (col("fp.consequent")[0] == col("seq.seq_second")[0]),
                    "left"
                ) \
                .select(
                    col("fp.antecedent"),
                    col("fp.consequent"),
                    col("fp.confidence"),
                    col("fp.lift"),
                    when(col("seq.seq_boost").isNull(), 1.0)
                        .otherwise(col("seq.seq_boost")).alias("seq_boost")
                )
        
        # Final score: confidence * lift * seq_boost
        self.hybrid_rules_df = self.hybrid_rules_df.withColumn(
            "hybrid_score",
            col("confidence") * col("lift") * col("seq_boost")
        )
        
        # OPTYMALIZACJA: Cache final rules
        self.hybrid_rules_df.cache()
        rules_count = self.hybrid_rules_df.count()  # Trigger
        print(f"[Spark] 🎯 Reguły hybrydowe: {rules_count}")
    
    def _get_rules_list(self) -> List:
        """Pobierz reguły z cache (top 50k po hybrid_score)"""
        if self._rules_cache is None and self.hybrid_rules_df is not None:
            self._rules_cache = self.hybrid_rules_df \
                .orderBy(col("hybrid_score").desc()) \
                .limit(50000) \
                .collect()
            print(f"[Spark] 💾 Cache: {len(self._rules_cache)} reguł")
        return self._rules_cache or []
    
    def get_recommendations(
        self, 
        cart_items: List[str], 
        strategy: str = 'hybrid',  # 'hybrid', 'confidence', 'lift'
        top_n: int = 5,
        min_support: Optional[float] = None,
        min_confidence: Optional[float] = None
    ) -> List[Dict]:
        """
        Generuj hybrydowe rekomendacje łączące FP-Growth + PrefixSpan
        
        Strategy:
        - 'hybrid': confidence * lift * seq_boost (NAJLEPSZE)
        - 'confidence': tylko confidence
        - 'lift': tylko lift
        """
        if self.hybrid_rules_df is None:
            return []
        
        cart_set = set(cart_items)
        recommendations = []
        
        # Użyj cache
        rules_list = self._get_rules_list()
        
        for rule in rules_list:
            antecedent = set(rule["antecedent"])
            consequent = list(rule["consequent"])
            confidence = float(rule["confidence"])
            lift = float(rule["lift"])
            seq_boost = float(rule["seq_boost"])
            hybrid_score = float(rule["hybrid_score"])
            
            # Filtruj
            if min_confidence and confidence < min_confidence:
                continue
            
            # Dopasuj do koszyka
            if antecedent.issubset(cart_set):
                # Pełne dopasowanie
                for product in consequent:
                    if product not in cart_set:
                        recommendations.append({
                            'product': product,
                            'confidence': confidence,
                            'lift': lift,
                            'seq_boost': seq_boost,
                            'hybrid_score': hybrid_score,
                            'antecedents': list(antecedent),
                            'match_type': 'full'
                        })
            elif len(antecedent.intersection(cart_set)) >= len(antecedent) * 0.5:
                # Częściowe dopasowanie (min 50%)
                overlap = len(antecedent.intersection(cart_set)) / len(antecedent)
                for product in consequent:
                    if product not in cart_set:
                        recommendations.append({
                            'product': product,
                            'confidence': confidence * overlap,
                            'lift': lift * overlap,
                            'seq_boost': seq_boost,
                            'hybrid_score': hybrid_score * overlap,
                            'antecedents': list(antecedent),
                            'match_type': 'partial'
                        })
        
        # Usuń duplikaty - najlepsza reguła dla każdego produktu
        unique_recs = {}
        score_key = 'hybrid_score' if strategy == 'hybrid' else strategy
        
        for rec in recommendations:
            product = rec['product']
            if product not in unique_recs or rec[score_key] > unique_recs[product][score_key]:
                unique_recs[product] = rec
        
        # Sortuj i zwróć top N
        sorted_recs = sorted(unique_recs.values(), key=lambda x: x[score_key], reverse=True)
        return sorted_recs[:top_n]
    
    def get_popular_products(self, limit: int = 10) -> List[Dict]:
        """Najpopularniejsze produkty"""
        sorted_products = sorted(self.product_counts.items(), key=lambda x: x[1], reverse=True)
        return [{'name': name, 'count': count} for name, count in sorted_products[:limit]]
    
    def get_all_products(self) -> List[str]:
        """Lista wszystkich produktów"""
        return sorted(self.all_products)
    
    def get_rules_for_cart(
        self, 
        cart_items: List[str],
        min_support: Optional[float] = None,
        min_confidence: Optional[float] = None
    ) -> List[Dict]:
        """Reguły pasujące do koszyka"""
        if self.hybrid_rules_df is None:
            return []
        
        cart_set = set(cart_items)
        matching_rules = []
        
        rules_list = self._get_rules_list()
        
        for rule in rules_list:
            antecedent = set(rule["antecedent"])
            confidence = float(rule["confidence"])
            
            if min_confidence and confidence < min_confidence:
                continue
            
            if antecedent.issubset(cart_set):
                matching_rules.append({
                    'antecedents': list(antecedent),
                    'consequents': list(rule["consequent"]),
                    'confidence': confidence,
                    'lift': float(rule["lift"]),
                    'seq_boost': float(rule["seq_boost"]),
                    'hybrid_score': float(rule["hybrid_score"])
                })
                
            if len(matching_rules) >= 100:
                break
        
        return matching_rules
    
    def get_all_rules(self, limit: int = 100) -> List[Dict]:
        """Wszystkie reguły (posortowane po hybrid_score)"""
        if self.hybrid_rules_df is None:
            return []
        
        rules_list = self.hybrid_rules_df \
            .orderBy(col("hybrid_score").desc()) \
            .limit(limit) \
            .collect()
        
        return [
            {
                'antecedents': list(rule["antecedent"]),
                'consequents': list(rule["consequent"]),
                'confidence': float(rule["confidence"]),
                'lift': float(rule["lift"]),
                'seq_boost': float(rule["seq_boost"]),
                'hybrid_score': float(rule["hybrid_score"])
            }
            for rule in rules_list
        ]
    
    def stop(self):
        """Zatrzymaj Spark i wyczyść cache"""
        if self.spark:
            # Unpersist wszystkie DataFrame
            if self.transactions_df:
                self.transactions_df.unpersist()
            if self.sequences_df:
                self.sequences_df.unpersist()
            if self.fpgrowth_rules_df:
                self.fpgrowth_rules_df.unpersist()
            if self.sequential_patterns_df:
                self.sequential_patterns_df.unpersist()
            if self.hybrid_rules_df:
                self.hybrid_rules_df.unpersist()
            
            self.spark.stop()
            self.spark = None
            print("[Spark] 🛑 Zatrzymano")


# Backward compatibility alias
FPGrowthEngine = HybridRecommendationEngine
