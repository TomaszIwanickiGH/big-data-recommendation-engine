"""
Promotions Engine - System generowania promocji i rabatów
"""
from typing import List, Dict, Optional
from dataclasses import dataclass
from enum import Enum


class PromotionType(str, Enum):
    BUY_X_GET_Y = "buy_x_get_y"      # Kup X, dostaniesz Y taniej
    QUANTITY = "quantity"             # Kup N sztuk tego samego produktu
    COMBO = "combo"                   # Kup zestaw produktów


@dataclass
class Promotion:
    """Reprezentacja promocji"""
    type: PromotionType
    description: str
    discount: int  # procent rabatu
    products: List[str]
    target_product: Optional[str]
    based_on: str  # 'lift' lub 'confidence'
    lift: Optional[float] = None
    confidence: Optional[float] = None


class PromotionsEngine:
    """Silnik do generowania promocji na podstawie reguł asocjacyjnych"""
    
    MAX_PROMOTIONS_PER_TYPE = 2
    MAX_TOTAL_PROMOTIONS = 4  # Organiczny limit przemyślanych promocji
    
    def __init__(self):
        self.generated_promotions = set()
    
    def calculate_discount_by_lift(self, lift: float) -> int:
        """
        Zwraca 0 dla słabych reguł (lift <= 1.2), eliminując śmieciowe promocje.
        """
        if lift is None or lift <= 1.2:
            return 0    # ZBYT SŁABE POWIĄZANIE = brak promocji
        elif lift <= 1.5:
            return 10   # Średnia reguła = 10% rabatu
        elif lift <= 2.0:
            return 15   # Silna reguła = 15% rabatu
        else:
            return 25   # Bardzo silna reguła = 25% rabatu
    
    def calculate_discount_by_confidence(self, confidence: float) -> int:
        """
        Zwraca 0 dla słabej pewności, urealnia rabaty.
        """
        if confidence <= 0.25:
            return 0    # ZBYT SŁABA PEWNOŚĆ = brak promocji
        elif confidence <= 0.5:
            # Interpolacja 10-20%
            return int(10 + (confidence - 0.25) * 40)
        else:
            # Interpolacja 20-40%, max 40%
            return min(40, int(20 + (confidence - 0.5) * 40))
    
    def generate_buy_x_get_y_promotions(
        self, 
        cart_items: List[str], 
        rules: List[Dict]
    ) -> List[Promotion]:
        promotions = []
        cart_set = set(cart_items)
        
        for rule in rules:
            antecedents = set(rule['antecedents'])
            consequents = set(rule['consequents'])
            
            if antecedents.issubset(cart_set):
                for target in consequents:
                    if target not in cart_set:
                        lift_discount = self.calculate_discount_by_lift(rule['lift'])
                        conf_discount = self.calculate_discount_by_confidence(rule['confidence'])
                        
                        if lift_discount >= conf_discount:
                            discount = lift_discount
                            based_on = 'lift'
                        else:
                            discount = conf_discount
                            based_on = 'confidence'
                        
                        # ORGANICZNY FILTR: Promocja powstaje TYLKO jeśli rabat >= 10%
                        # Oznacza to, że produkty muszą być faktycznie ze sobą silnie powiązane!
                        if discount >= 10:
                            promo_key = f"buy_x_get_y_{','.join(sorted(antecedents))}_{target}"
                            if promo_key not in self.generated_promotions:
                                self.generated_promotions.add(promo_key)
                                
                                antecedents_str = ', '.join(antecedents)
                                promotions.append(Promotion(
                                    type=PromotionType.BUY_X_GET_Y,
                                    description=f"Kup {antecedents_str} - {target} {discount}% taniej!",
                                    discount=discount,
                                    products=list(antecedents),
                                    target_product=target,
                                    based_on=based_on,
                                    lift=rule['lift'],
                                    confidence=rule['confidence']
                                ))
            
            if len(promotions) >= self.MAX_PROMOTIONS_PER_TYPE:
                break
        
        return promotions[:self.MAX_PROMOTIONS_PER_TYPE]
    
    def generate_quantity_promotions(
        self, 
        cart_items: List[str], 
        rules: List[Dict]
    ) -> List[Promotion]:
        promotions = []
        
        popular_in_cart = []
        for item in cart_items:
            for rule in rules:
                if item in rule['antecedents'] or item in rule['consequents']:
                    popular_in_cart.append({
                        'item': item,
                        'lift': rule['lift'],
                        'confidence': rule['confidence']
                    })
                    break
        
        popular_in_cart.sort(key=lambda x: x['lift'], reverse=True)
        
        for item_data in popular_in_cart[:self.MAX_PROMOTIONS_PER_TYPE]:
            item = item_data['item']
            promo_key = f"quantity_{item}"
            
            if promo_key not in self.generated_promotions:
                self.generated_promotions.add(promo_key)
                
                base_discount = self.calculate_discount_by_lift(item_data['lift'])
                # Wyświetl zniżkę ilościową tylko jeśli produkt jest często kupowany w seriach (base_discount >= 15)
                if base_discount >= 15:
                    promotions.append(Promotion(
                        type=PromotionType.QUANTITY,
                        description=f"3x {item} w cenie 2! (Oszczędzasz 33%)",
                        discount=33,
                        products=[item],
                        target_product=item,
                        based_on='lift',
                        lift=item_data['lift'],
                        confidence=item_data['confidence']
                    ))
        
        return promotions[:self.MAX_PROMOTIONS_PER_TYPE]
    
    def generate_combo_promotions(
        self, 
        cart_items: List[str], 
        rules: List[Dict]
    ) -> List[Promotion]:
        promotions = []
        cart_set = set(cart_items)
        
        # Tylko super silne comba (lift > 1.8)
        combo_rules = [r for r in rules if len(r['antecedents']) >= 2 and r['lift'] > 1.8]
        combo_rules.sort(key=lambda x: x['lift'], reverse=True)
        
        for rule in combo_rules[:self.MAX_PROMOTIONS_PER_TYPE]:
            antecedents = set(rule['antecedents'])
            consequents = rule['consequents']
            
            in_cart = antecedents.intersection(cart_set)
            missing = antecedents - cart_set
            
            if len(in_cart) >= 1 and len(missing) <= 1:
                target = consequents[0] if consequents else list(missing)[0] if missing else None
                
                if target and target not in cart_set:
                    discount = self.calculate_discount_by_lift(rule['lift'])
                    
                    if discount >= 15:
                        promo_key = f"combo_{','.join(sorted(antecedents))}_{target}"
                        if promo_key not in self.generated_promotions:
                            self.generated_promotions.add(promo_key)
                            
                            antecedents_str = ' + '.join(antecedents)
                            promotions.append(Promotion(
                                type=PromotionType.COMBO,
                                description=f"🔥 Combo: kup {antecedents_str} → {target} -{discount}%!",
                                discount=discount,
                                products=list(antecedents),
                                target_product=target,
                                based_on='lift',
                                lift=rule['lift'],
                                confidence=rule['confidence']
                            ))
        
        return promotions[:self.MAX_PROMOTIONS_PER_TYPE]
    
    def generate_promotions(
        self, 
        cart_items: List[str], 
        rules: List[Dict]
    ) -> List[Dict]:
        print(f"[Promotions] Generowanie promocji dla koszyka: {cart_items}")
        
        self.generated_promotions.clear()
        all_promotions = []
        
        if not rules:
            return []
        
        sorted_rules = sorted(rules, key=lambda x: x['lift'], reverse=True)
        
        buy_x_get_y = self.generate_buy_x_get_y_promotions(cart_items, sorted_rules)
        quantity = self.generate_quantity_promotions(cart_items, sorted_rules)
        combo = self.generate_combo_promotions(cart_items, sorted_rules)
        
        all_promotions.extend(buy_x_get_y)
        all_promotions.extend(quantity)
        all_promotions.extend(combo)
        
        # Sortuj po ostatecznym rabacie
        all_promotions.sort(key=lambda x: x.discount, reverse=True)
        
        # Tniemy do max 4 najlepszych organicznych powiązań (zniknęła sztuczna kalkulacja)
        all_promotions = all_promotions[:self.MAX_TOTAL_PROMOTIONS]
        
        return [
            {
                'type': p.type.value,
                'description': p.description,
                'discount': p.discount,
                'products': p.products,
                'target_product': p.target_product,
                'based_on': p.based_on,
                'lift': p.lift,
                'confidence': p.confidence
            }
            for p in all_promotions
        ]