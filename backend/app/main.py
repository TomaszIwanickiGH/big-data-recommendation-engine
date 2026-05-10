"""
FreshMart API - Hybrydowy System Rekomendacji
FastAPI backend z Apache Spark FP-Growth + PrefixSpan
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import os

from .fpgrowth_engine import HybridRecommendationEngine
from .promotions import PromotionsEngine


# ==================== Configuration ====================

DATA_PATH = os.getenv('DATA_PATH', 'data/Groceries_dataset.csv')
# Niskie progi = więcej różnorodnych reguł
MIN_SUPPORT = float(os.getenv('MIN_SUPPORT', '0.001'))
MIN_CONFIDENCE = float(os.getenv('MIN_CONFIDENCE', '0.1'))


# ==================== Pydantic Models ====================

class RecommendationRequest(BaseModel):
    cart_items: List[str]
    strategy: str = 'confidence'  # 'confidence' lub 'lift'
    top_n: int = 5
    min_support: Optional[float] = None
    min_confidence: Optional[float] = None


class PromotionRequest(BaseModel):
    cart_items: List[str]
    min_support: Optional[float] = None
    min_confidence: Optional[float] = None


class RulesFilterRequest(BaseModel):
    min_support: Optional[float] = None
    min_confidence: Optional[float] = None
    limit: int = 100


# ==================== Initialize App ====================

app = FastAPI(
    title="FreshMart - Hybrydowy System Rekomendacji",
    description="API z Apache Spark FP-Growth + PrefixSpan (sekwencje czasowe)",
    version="3.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize engines
recommendation_engine = HybridRecommendationEngine(DATA_PATH, MIN_SUPPORT, MIN_CONFIDENCE)
promotions_engine = PromotionsEngine()


# ==================== Startup ====================

@app.on_event("startup")
async def startup_event():
    """Załaduj dane i wytrenuj hybrydowy model"""
    print("=" * 60)
    print("🚀 FreshMart - Hybrydowy System (FP-Growth + PrefixSpan)")
    print("=" * 60)
    
    if recommendation_engine.load_data():
        success = recommendation_engine.fit()
        if success:
            rules_count = recommendation_engine.hybrid_rules_df.count() if recommendation_engine.hybrid_rules_df else 0
            print("=" * 60)
            print(f"✅ System gotowy! Reguły: {rules_count}")
            print("=" * 60)
        else:
            print("⚠️ Brak reguł")
    else:
        print("❌ Błąd ładowania danych!")


@app.on_event("shutdown")
async def shutdown_event():
    """Zatrzymaj Spark"""
    recommendation_engine.stop()


# ==================== Endpoints ====================

@app.get("/")
async def root():
    """Strona główna API"""
    return {
        "message": "🛒 FreshMart API - System Rekomendacji (PySpark)",
        "engine": "Apache Spark FP-Growth",
        "docs": "/docs",
        "endpoints": {
            "products": "/products",
            "popular": "/popular",
            "recommendations": "/recommendations",
            "promotions": "/promotions",
            "rules": "/rules"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    rules_count = 0
    if recommendation_engine.hybrid_rules_df is not None:
        try:
            rules_count = recommendation_engine.hybrid_rules_df.count()
        except:
            pass
    return {
        "status": "healthy", 
        "engine": "Hybrid FP-Growth + PrefixSpan",
        "rules_count": rules_count,
        "config": {
            "min_support": MIN_SUPPORT,
            "min_confidence": MIN_CONFIDENCE
        }
    }


@app.get("/products")
async def get_products():
    """Pobierz listę wszystkich produktów"""
    products = recommendation_engine.get_all_products()
    if not products:
        products = list(recommendation_engine.product_counts.keys())
    return products


@app.get("/popular")
async def get_popular_products(limit: int = 10):
    """Pobierz najpopularniejsze produkty"""
    return recommendation_engine.get_popular_products(limit)


@app.post("/recommendations")
async def get_recommendations(request: RecommendationRequest):
    """
    Generuj hybrydowe rekomendacje (FP-Growth + PrefixSpan)
    
    - **cart_items**: Lista produktów w koszyku
    - **strategy**: 'hybrid' (najlepsze), 'confidence', 'lift'
    - **top_n**: Liczba rekomendacji (domyślnie 5)
    - **min_support**: Minimalny support
    - **min_confidence**: Minimalna confidence
    """
    if not request.cart_items:
        return []
    
    if request.strategy not in ['hybrid', 'confidence', 'lift']:
        raise HTTPException(status_code=400, detail="Strategy must be 'hybrid', 'confidence' or 'lift'")
    
    recommendations = recommendation_engine.get_recommendations(
        cart_items=request.cart_items,
        strategy=request.strategy,
        top_n=request.top_n,
        min_support=request.min_support,
        min_confidence=request.min_confidence
    )
    
    return recommendations


@app.post("/promotions")
async def get_promotions(request: PromotionRequest):
    """Generuj promocje na podstawie reguł"""
    if not request.cart_items:
        return []
    
    rules = recommendation_engine.get_rules_for_cart(
        cart_items=request.cart_items,
        min_support=request.min_support,
        min_confidence=request.min_confidence
    )
    
    promotions = promotions_engine.generate_promotions(
        cart_items=request.cart_items,
        rules=rules
    )
    
    return promotions


@app.get("/rules")
async def get_rules(limit: int = 100):
    """Pobierz hybrydowe reguły"""
    return recommendation_engine.get_all_rules(limit)


@app.post("/rules/filter")
async def filter_rules(request: RulesFilterRequest):
    """Filtruj reguły po min_support i min_confidence"""
    all_rules = recommendation_engine.get_all_rules(1000)
    
    filtered = all_rules
    if request.min_support:
        filtered = [r for r in filtered if r.get('support', 0) >= request.min_support]
    if request.min_confidence:
        filtered = [r for r in filtered if r['confidence'] >= request.min_confidence]
    
    return filtered[:request.limit]


@app.post("/retrain")
async def retrain_model(min_support: float = 0.001, min_confidence: float = 0.1):
    """Przetrenuj hybrydowy model z nowymi parametrami"""
    recommendation_engine.min_support = min_support
    recommendation_engine.min_confidence = min_confidence
    
    success = recommendation_engine.fit()
    if success:
        rules_count = recommendation_engine.hybrid_rules_df.count() if recommendation_engine.hybrid_rules_df else 0
        return {
            "status": "success",
            "engine": "Hybrid FP-Growth + PrefixSpan",
            "rules_count": rules_count,
            "min_support": min_support,
            "min_confidence": min_confidence
        }
    else:
        raise HTTPException(status_code=500, detail="Failed to retrain model")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
