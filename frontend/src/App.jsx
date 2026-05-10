import { useState, useEffect, useCallback } from 'react'
import { ShoppingCart, Sparkles, Tag, TrendingUp, Package, Filter, X, Plus, Minus, RefreshCw, AlertCircle } from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

// ==================== API Hooks ====================
function useApi() {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const fetchApi = useCallback(async (endpoint, options = {}) => {
    setLoading(true)
    setError(null)
    try {
      console.log(`[API] Fetching: ${API_URL}${endpoint}`)
      const response = await fetch(`${API_URL}${endpoint}`, {
        headers: { 'Content-Type': 'application/json' },
        ...options,
      })
      if (!response.ok) {
        const errorText = await response.text()
        console.error(`[API] Error ${response.status}:`, errorText)
        throw new Error(`HTTP ${response.status}`)
      }
      const data = await response.json()
      console.log(`[API] Response:`, data)
      return data
    } catch (err) {
      console.error(`[API] Fetch error:`, err)
      setError(err.message)
      return null
    } finally {
      setLoading(false)
    }
  }, [])

  return { fetchApi, loading, error }
}


const MetricsChart = ({ recommendations }) => {
  if (!recommendations || !Array.isArray(recommendations) || recommendations.length === 0) {
    return null;
  }

  try {
    const data = recommendations.map(rec => {
      // Pobieramy nazwę niezależnie od tego, czy backend zwraca 'item', 'product' czy 'consequents'
      const nameRaw = rec?.item || rec?.product || rec?.name || rec?.consequents;
      const name = Array.isArray(nameRaw) ? nameRaw.join(', ') : (nameRaw || 'Brak nazwy');

      return {
        name: name,
        confidence: Math.round((rec?.confidence || 0) * 100),
        lift: parseFloat(Number(rec?.lift || 0).toFixed(2))
      };
    });

    return (
      <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-100 mt-6 animate-fade-in">
        <h3 className="text-lg font-semibold text-gray-800 mb-4 flex items-center">
          <TrendingUp className="w-5 h-5 mr-2 text-indigo-500" />
          Analiza Wskaźników (Confidence vs Lift)
        </h3>
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data} margin={{ top: 5, right: 0, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="name" tick={{ fontSize: 12 }} />
              <YAxis yAxisId="left" orientation="left" stroke="#6366f1" tickFormatter={(v) => `${v}%`} />
              <YAxis yAxisId="right" orientation="right" stroke="#10b981" />
              <Tooltip contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }} />
              <Legend />
              <Bar yAxisId="left" dataKey="confidence" name="Pewność (Confidence %)" fill="#6366f1" radius={[4, 4, 0, 0]} />
              <Bar yAxisId="right" dataKey="lift" name="Siła reguły (Lift)" fill="#10b981" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    );
  } catch (error) {
    console.error("Błąd generowania wykresu:", error);
    return null;
  }
};

// ==================== Components ====================

function Header({ cartCount }) {
  return (
    <header className="bg-gradient-to-r from-green-600 to-green-700 text-white shadow-lg sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Package className="w-8 h-8" />
            <div>
              <h1 className="text-2xl font-bold">FreshMart</h1>
              <p className="text-green-200 text-sm">System Rekomendacji Produktów</p>
            </div>
          </div>
          <div className="flex items-center gap-2 bg-white/20 px-4 py-2 rounded-full">
            <ShoppingCart className="w-5 h-5" />
            <span className="font-semibold">{cartCount} produktów</span>
          </div>
        </div>
      </div>
    </header>
  )
}

function ProductCard({ product, onAdd, inCart, quantity, onRemove }) {
  const getCategoryEmoji = (name) => {
    const lower = name.toLowerCase()
    if (lower.includes('milk') || lower.includes('yogurt') || lower.includes('cream')) return '🥛'
    if (lower.includes('bread') || lower.includes('rolls')) return '🍞'
    if (lower.includes('vegetables') || lower.includes('fruit')) return '🥬'
    if (lower.includes('meat') || lower.includes('beef') || lower.includes('pork') || lower.includes('chicken')) return '🥩'
    if (lower.includes('fish') || lower.includes('seafood')) return '🐟'
    if (lower.includes('cheese')) return '🧀'
    if (lower.includes('egg')) return '🥚'
    if (lower.includes('butter')) return '🧈'
    if (lower.includes('coffee')) return '☕'
    if (lower.includes('tea')) return '🍵'
    if (lower.includes('juice') || lower.includes('water') || lower.includes('soda')) return '🥤'
    if (lower.includes('wine') || lower.includes('beer')) return '🍷'
    if (lower.includes('chocolate') || lower.includes('candy')) return '🍫'
    if (lower.includes('ice cream')) return '🍦'
    if (lower.includes('pasta') || lower.includes('spaghetti')) return '🍝'
    if (lower.includes('rice')) return '🍚'
    if (lower.includes('cereal') || lower.includes('oat')) return '🥣'
    return '🛒'
  }

  return (
    <div className={`bg-white rounded-xl shadow-sm border-2 transition-all duration-200 hover:shadow-md ${inCart ? 'border-green-400 bg-green-50' : 'border-transparent hover:border-green-200'}`}>
      <div className="p-4">
        <div className="text-4xl text-center mb-3">{getCategoryEmoji(product)}</div>
        <h3 className="font-medium text-gray-800 text-center text-sm mb-3 min-h-[40px] flex items-center justify-center">
          {product}
        </h3>
        {inCart ? (
          <div className="flex items-center justify-center gap-2">
            <button
              onClick={() => onRemove(product)}
              className="p-2 rounded-lg bg-red-100 text-red-600 hover:bg-red-200 transition-colors"
            >
              <Minus className="w-4 h-4" />
            </button>
            <span className="font-bold text-green-700 min-w-[24px] text-center">{quantity}</span>
            <button
              onClick={() => onAdd(product)}
              className="p-2 rounded-lg bg-green-100 text-green-600 hover:bg-green-200 transition-colors"
            >
              <Plus className="w-4 h-4" />
            </button>
          </div>
        ) : (
          <button
            onClick={() => onAdd(product)}
            className="w-full py-2 px-4 bg-green-500 text-white rounded-lg font-medium hover:bg-green-600 transition-colors flex items-center justify-center gap-2"
          >
            <Plus className="w-4 h-4" />
            Dodaj
          </button>
        )}
      </div>
    </div>
  )
}

function Cart({ items, onRemove, onClear }) {
  if (Object.keys(items).length === 0) {
    return (
      <div className="bg-white rounded-xl shadow-sm p-6 text-center">
        <ShoppingCart className="w-12 h-12 mx-auto text-gray-300 mb-3" />
        <p className="text-gray-500">Koszyk jest pusty</p>
        <p className="text-gray-400 text-sm">Dodaj produkty aby zobaczyć rekomendacje</p>
      </div>
    )
  }

  return (
    <div className="bg-white rounded-xl shadow-sm">
      <div className="p-4 border-b flex items-center justify-between">
        <h2 className="font-bold text-gray-800 flex items-center gap-2">
          <ShoppingCart className="w-5 h-5 text-green-600" />
          Twój koszyk
        </h2>
        <button
          onClick={onClear}
          className="text-sm text-red-500 hover:text-red-700 flex items-center gap-1"
        >
          <X className="w-4 h-4" />
          Wyczyść
        </button>
      </div>
      <div className="p-4 max-h-[300px] overflow-y-auto">
        {Object.entries(items).map(([product, qty]) => (
          <div key={product} className="flex items-center justify-between py-2 border-b last:border-0">
            <span className="text-gray-700">{product}</span>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-500">x{qty}</span>
              <button
                onClick={() => onRemove(product)}
                className="p-1 text-red-400 hover:text-red-600"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

function Recommendations({ recommendations, strategy, onStrategyChange, onAddToCart, loading }) {
  return (
    <div className="bg-white rounded-xl shadow-sm">
      <div className="p-4 border-b">
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-bold text-gray-800 flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-yellow-500" />
            Rekomendacje
          </h2>
          {loading && <RefreshCw className="w-4 h-4 animate-spin text-green-500" />}
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => onStrategyChange('confidence')}
            className={`px-3 py-1 rounded-full text-sm font-medium transition-colors ${strategy === 'confidence'
              ? 'bg-green-500 text-white'
              : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
              }`}
          >
            Confidence
          </button>
          <button
            onClick={() => onStrategyChange('lift')}
            className={`px-3 py-1 rounded-full text-sm font-medium transition-colors ${strategy === 'lift'
              ? 'bg-green-500 text-white'
              : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
              }`}
          >
            Lift
          </button>
        </div>
      </div>
      <div className="p-4 max-h-[400px] overflow-y-auto">
        {recommendations.length === 0 ? (
          <p className="text-gray-400 text-center py-4">
            Dodaj produkty do koszyka aby zobaczyć rekomendacje
          </p>
        ) : (
          <div className="space-y-3">
            {recommendations.map((rec, idx) => (
              <div
                key={idx}
                className="p-3 bg-gradient-to-r from-green-50 to-emerald-50 rounded-lg border border-green-100 animate-fade-in"
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <p className="font-medium text-gray-800">{rec.product}</p>
                    <p className="text-xs text-gray-500 mt-1">
                      Klienci kupili też ten produkt
                    </p>
                  </div>
                  <button
                    onClick={() => onAddToCart(rec.product)}
                    className="p-2 bg-green-500 text-white rounded-lg hover:bg-green-600 transition-colors"
                  >
                    <Plus className="w-4 h-4" />
                  </button>
                </div>
                <div className="flex gap-4 mt-2 text-xs">
                  <span className="text-green-700">
                    Confidence: {(rec.confidence * 100).toFixed(1)}%
                  </span>
                  <span className="text-blue-700">
                    Lift: {rec.lift.toFixed(2)}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

function Promotions({ promotions, loading }) {
  const getPromotionIcon = (type) => {
    switch (type) {
      case 'buy_x_get_y': return '🎁'
      case 'quantity': return '📦'
      case 'combo': return '🔥'
      default: return '💰'
    }
  }

  const getPromotionColor = (discount) => {
    if (discount >= 30) return 'from-red-500 to-orange-500'
    if (discount >= 20) return 'from-orange-500 to-yellow-500'
    return 'from-yellow-500 to-green-500'
  }

  return (
    <div className="bg-white rounded-xl shadow-sm">
      <div className="p-4 border-b">
        <h2 className="font-bold text-gray-800 flex items-center gap-2">
          <Tag className="w-5 h-5 text-red-500" />
          Promocje dla Ciebie
          {loading && <RefreshCw className="w-4 h-4 animate-spin text-green-500 ml-auto" />}
        </h2>
      </div>
      <div className="p-4 max-h-[300px] overflow-y-auto">
        {promotions.length === 0 ? (
          <p className="text-gray-400 text-center py-4">
            Dodaj produkty aby odblokować promocje
          </p>
        ) : (
          <div className="space-y-3">
            {promotions.map((promo, idx) => (
              <div
                key={idx}
                className="relative overflow-hidden rounded-lg animate-fade-in"
              >
                <div className={`absolute inset-0 bg-gradient-to-r ${getPromotionColor(promo.discount)} opacity-10`} />
                <div className="relative p-3 border border-orange-200 rounded-lg">
                  <div className="flex items-start gap-3">
                    <span className="text-2xl">{getPromotionIcon(promo.type)}</span>
                    <div className="flex-1">
                      <p className="font-medium text-gray-800">{promo.description}</p>
                      <div className="flex items-center gap-2 mt-1">
                        <span className="px-2 py-0.5 bg-red-100 text-red-700 rounded-full text-xs font-bold">
                          -{promo.discount}%
                        </span>
                        <span className="text-xs text-gray-500">
                          na podstawie {promo.based_on}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

function PopularProducts({ products, onAddToCart }) {
  return (
    <div className="bg-white rounded-xl shadow-sm">
      <div className="p-4 border-b">
        <h2 className="font-bold text-gray-800 flex items-center gap-2">
          <TrendingUp className="w-5 h-5 text-purple-500" />
          Najpopularniejsze
        </h2>
      </div>
      <div className="p-4">
        <div className="flex flex-wrap gap-2">
          {products.slice(0, 10).map((product, idx) => (
            <button
              key={idx}
              onClick={() => onAddToCart(product.name)}
              className="px-3 py-1.5 bg-purple-50 text-purple-700 rounded-full text-sm hover:bg-purple-100 transition-colors flex items-center gap-1"
            >
              <span>{product.name}</span>
              <span className="text-purple-400 text-xs">({product.count})</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}

function FilterPanel({ minSupport, minConfidence, onMinSupportChange, onMinConfidenceChange, topN, onTopNChange }) {
  return (
    <div className="bg-white rounded-xl shadow-sm">
      <div className="p-4 border-b">
        <h2 className="font-bold text-gray-800 flex items-center gap-2">
          <Filter className="w-5 h-5 text-blue-500" />
          Filtrowanie reguł
        </h2>
      </div>
      <div className="p-4 space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Min Support: {minSupport}
          </label>
          <input
            type="range"
            min="0.001"
            max="0.1"
            step="0.001"
            value={minSupport}
            onChange={(e) => onMinSupportChange(parseFloat(e.target.value))}
            className="w-full accent-green-500"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Min Confidence: {minConfidence}
          </label>
          <input
            type="range"
            min="0.05"
            max="0.5"
            step="0.01"
            value={minConfidence}
            onChange={(e) => onMinConfidenceChange(parseFloat(e.target.value))}
            className="w-full accent-green-500"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Top N rekomendacji: {topN}
          </label>
          <input
            type="range"
            min="3"
            max="15"
            step="1"
            value={topN}
            onChange={(e) => onTopNChange(parseInt(e.target.value))}
            className="w-full accent-green-500"
          />
        </div>
      </div>
    </div>
  )
}

// ==================== Main App ====================

export default function App() {
  const { fetchApi, loading, error: apiError } = useApi()

  // State
  const [products, setProducts] = useState([])
  const [cart, setCart] = useState({})
  const [recommendations, setRecommendations] = useState([])
  const [promotions, setPromotions] = useState([])
  const [popularProducts, setPopularProducts] = useState([])
  const [strategy, setStrategy] = useState('confidence')
  const [minSupport, setMinSupport] = useState(0.005)
  const [minConfidence, setMinConfidence] = useState(0.05)
  const [topN, setTopN] = useState(5)
  const [searchTerm, setSearchTerm] = useState('')
  const [recLoading, setRecLoading] = useState(false)
  const [promoLoading, setPromoLoading] = useState(false)
  const [connectionError, setConnectionError] = useState(null)

  // Load products and popular items on mount
  useEffect(() => {
    const loadInitialData = async () => {
      console.log('[App] Loading initial data...')
      try {
        const [productsData, popularData] = await Promise.all([
          fetchApi('/products'),
          fetchApi('/popular?limit=10')
        ])
        if (productsData) {
          setProducts(productsData)
          setConnectionError(null)
          console.log(`[App] Loaded ${productsData.length} products`)
        } else {
          setConnectionError('Nie można połączyć z API. Sprawdź czy backend działa na http://localhost:8000')
        }
        if (popularData) setPopularProducts(popularData)
      } catch (err) {
        console.error('[App] Initial load error:', err)
        setConnectionError('Błąd połączenia z backendem')
      }
    }
    loadInitialData()
  }, [fetchApi])

  // Fetch recommendations and promotions when cart changes
  useEffect(() => {
    const cartItems = Object.keys(cart)
    if (cartItems.length === 0) {
      setRecommendations([])
      setPromotions([])
      return
    }

    const fetchRecommendations = async () => {
      setRecLoading(true)
      const data = await fetchApi('/recommendations', {
        method: 'POST',
        body: JSON.stringify({
          cart_items: cartItems,
          strategy,
          min_support: minSupport,
          min_confidence: minConfidence,
          top_n: topN
        })
      })
      if (data) setRecommendations(data)
      setRecLoading(false)
    }

    const fetchPromotions = async () => {
      setPromoLoading(true)
      const data = await fetchApi('/promotions', {
        method: 'POST',
        body: JSON.stringify({
          cart_items: cartItems,
          min_support: minSupport,
          min_confidence: minConfidence
        })
      })
      if (data) setPromotions(data)
      setPromoLoading(false)
    }

    const debounce = setTimeout(() => {
      fetchRecommendations()
      fetchPromotions()
    }, 300)

    return () => clearTimeout(debounce)
  }, [cart, strategy, minSupport, minConfidence, topN, fetchApi])

  // Cart operations
  const addToCart = (product) => {
    setCart(prev => ({
      ...prev,
      [product]: (prev[product] || 0) + 1
    }))
  }

  const removeFromCart = (product) => {
    setCart(prev => {
      const newCart = { ...prev }
      if (newCart[product] > 1) {
        newCart[product]--
      } else {
        delete newCart[product]
      }
      return newCart
    })
  }

  const clearCart = () => setCart({})

  // Filter products by search
  const filteredProducts = products.filter(p =>
    p.toLowerCase().includes(searchTerm.toLowerCase())
  )

  const cartCount = Object.values(cart).reduce((sum, qty) => sum + qty, 0)

  return (
    <div className="min-h-screen bg-gray-50">
      <Header cartCount={cartCount} />

      {/* Connection Error Banner */}
      {connectionError && (
        <div className="bg-red-100 border-b border-red-200 px-4 py-3">
          <div className="max-w-7xl mx-auto flex items-center gap-3 text-red-700">
            <AlertCircle className="w-5 h-5 flex-shrink-0" />
            <p className="text-sm">
              <strong>Błąd połączenia:</strong> {connectionError}
            </p>
          </div>
        </div>
      )}

      <main className="max-w-7xl mx-auto px-4 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left column - Products */}
          <div className="lg:col-span-2 space-y-6">
            {/* Search */}
            <div className="bg-white rounded-xl shadow-sm p-4">
              <input
                type="text"
                placeholder="🔍 Szukaj produktów..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full px-4 py-3 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500 focus:border-transparent"
              />
            </div>

            {/* Popular Products */}
            <PopularProducts products={popularProducts} onAddToCart={addToCart} />

            {/* Product Grid */}
            <div className="bg-white rounded-xl shadow-sm p-4">
              <h2 className="font-bold text-gray-800 mb-4">Wszystkie produkty ({filteredProducts.length})</h2>
              {loading && products.length === 0 ? (
                <div className="flex items-center justify-center py-12">
                  <RefreshCw className="w-8 h-8 animate-spin text-green-500" />
                </div>
              ) : (
                <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3">
                  {filteredProducts.map((product, idx) => (
                    <ProductCard
                      key={idx}
                      product={product}
                      onAdd={addToCart}
                      onRemove={removeFromCart}
                      inCart={!!cart[product]}
                      quantity={cart[product] || 0}
                    />
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Right column - Cart, Recommendations, Promotions */}
          <div className="space-y-6">
            <Cart items={cart} onRemove={removeFromCart} onClear={clearCart} />
            <FilterPanel
              minSupport={minSupport}
              minConfidence={minConfidence}
              topN={topN}
              onMinSupportChange={setMinSupport}
              onMinConfidenceChange={setMinConfidence}
              onTopNChange={setTopN}
            />
            <Recommendations
              recommendations={recommendations}
              strategy={strategy}
              onStrategyChange={setStrategy}
              onAddToCart={addToCart}
              loading={recLoading}
            />

            <MetricsChart recommendations={recommendations} />

            <Promotions promotions={promotions} loading={promoLoading} />
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="bg-gray-800 text-gray-400 py-6 mt-12">
        <div className="max-w-7xl mx-auto px-4 text-center">
          <p>🛒 FreshMart - System Rekomendacji Produktów</p>
          <p className="text-sm mt-1">Projekt z Eksploracji Danych | FP-Growth Algorithm</p>
        </div>
      </footer>
    </div>
  )
}
