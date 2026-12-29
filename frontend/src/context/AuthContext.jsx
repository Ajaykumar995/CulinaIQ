import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import api from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [restaurants, setRestaurants] = useState([])
  const [selectedRestaurantId, setSelectedRestaurantId] = useState(() => {
    const saved = localStorage.getItem('foodsaver_restaurant_id')
    return saved ? Number(saved) : null
  })
  const [loading, setLoading] = useState(true)

  const refreshRestaurants = useCallback(async () => {
    const { data } = await api.get('/restaurants')
    setRestaurants(data)
    if (data.length > 0) {
      setSelectedRestaurantId((prev) => {
        const exists = data.some((r) => r.id === prev)
        const nextId = exists ? prev : data[0].id
        localStorage.setItem('foodsaver_restaurant_id', String(nextId))
        return nextId
      })
    } else {
      setSelectedRestaurantId(null)
    }
  }, [])

  useEffect(() => {
    const token = localStorage.getItem('foodsaver_token')
    if (!token) {
      setLoading(false)
      return
    }
    api
      .get('/auth/me')
      .then(async (res) => {
        setUser(res.data)
        await refreshRestaurants()
      })
      .catch(() => {
        localStorage.removeItem('foodsaver_token')
        setUser(null)
      })
      .finally(() => setLoading(false))
  }, [refreshRestaurants])

  const login = async (email, password) => {
    const { data } = await api.post('/auth/login', { email, password })
    localStorage.setItem('foodsaver_token', data.access_token)
    setUser(data.user)
    await refreshRestaurants()
    return data
  }

  const register = async (full_name, email, password) => {
    const { data } = await api.post('/auth/register', { full_name, email, password })
    localStorage.setItem('foodsaver_token', data.access_token)
    setUser(data.user)
    await refreshRestaurants()
    return data
  }

  const logout = () => {
    localStorage.removeItem('foodsaver_token')
    localStorage.removeItem('foodsaver_restaurant_id')
    setUser(null)
    setRestaurants([])
    setSelectedRestaurantId(null)
  }

  const selectRestaurant = (id) => {
    const numId = Number(id)
    setSelectedRestaurantId(numId)
    localStorage.setItem('foodsaver_restaurant_id', String(numId))
  }

  const activeRestaurant = restaurants.find((r) => r.id === selectedRestaurantId) || null

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        restaurants,
        selectedRestaurantId,
        activeRestaurant,
        selectRestaurant,
        refreshRestaurants,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
