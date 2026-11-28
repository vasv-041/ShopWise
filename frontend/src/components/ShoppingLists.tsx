'use client'

import { useState } from 'react'
import { Plus, Trash2, CheckSquare, Square, Share2 } from 'lucide-react'
import { toast } from 'sonner'
import { cn } from '@/lib/utils'

interface ListItem {
  id: string
  name: string
  qty: string
  targetPrice?: string
  checked: boolean
  category: string
}

interface ShoppingList {
  id: string
  name: string
  items: ListItem[]
  budget?: string
}

const CATEGORY_EMOJIS: Record<string, string> = {
  Dairy: '🥛', Grains: '🌾', Oils: '🛢️', Spices: '🌶️', Snacks: '🍿', Other: '🛒'
}

const DEFAULT_LIST: ShoppingList = {
  id: '1',
  name: 'Weekly Essentials',
  items: [
    { id: '1', name: 'Basmati Rice', qty: '1 kg', targetPrice: '₹120', checked: false, category: 'Grains' },
    { id: '2', name: 'Amul Butter', qty: '500g', targetPrice: '₹290', checked: true, category: 'Dairy' },
    { id: '3', name: 'Toor Dal', qty: '500g', targetPrice: '₹85', checked: false, category: 'Grains' },
    { id: '4', name: 'Sunflower Oil', qty: '1L', targetPrice: '₹140', checked: false, category: 'Oils' },
  ],
  budget: '₹1,200',
}

export default function ShoppingLists() {
  const [lists, setLists] = useState<ShoppingList[]>([DEFAULT_LIST])
  const [activeList, setActiveList] = useState('1')
  const [newItem, setNewItem] = useState('')
  const [newListName, setNewListName] = useState('')

  const list = lists.find((l) => l.id === activeList)

  const toggleItem = (itemId: string) => {
    setLists((prev) => prev.map((l) =>
      l.id === activeList
        ? { ...l, items: l.items.map((i) => i.id === itemId ? { ...i, checked: !i.checked } : i) }
        : l
    ))
  }

  const addItem = () => {
    if (!newItem.trim()) return
    const item: ListItem = {
      id: crypto.randomUUID(),
      name: newItem.trim(),
      qty: '',
      checked: false,
      category: 'Other',
    }
    setLists((prev) => prev.map((l) =>
      l.id === activeList ? { ...l, items: [...l.items, item] } : l
    ))
    setNewItem('')
  }

  const removeItem = (itemId: string) => {
    setLists((prev) => prev.map((l) =>
      l.id === activeList ? { ...l, items: l.items.filter((i) => i.id !== itemId) } : l
    ))
  }

  const addList = () => {
    if (!newListName.trim()) return
    const newL: ShoppingList = { id: crypto.randomUUID(), name: newListName.trim(), items: [] }
    setLists((prev) => [...prev, newL])
    setActiveList(newL.id)
    setNewListName('')
  }

  const checkedCount = list?.items.filter((i) => i.checked).length ?? 0

  return (
    <div className="grid md:grid-cols-3 gap-6">
      {/* Lists sidebar */}
      <div className="card p-4 space-y-3 md:col-span-1">
        <div className="flex items-center justify-between">
          <div className="font-bold text-brand-charcoal">My Lists</div>
          <button className="text-xs text-brand-forest font-semibold">+ New</button>
        </div>

        <div className="space-y-1">
          {lists.map((l) => (
            <button
              key={l.id}
              onClick={() => setActiveList(l.id)}
              className={cn(
                'w-full text-left px-3 py-2.5 rounded-xl transition text-sm',
                activeList === l.id ? 'bg-brand-forest text-brand-ivory' : 'hover:bg-brand-beige text-brand-charcoal'
              )}
            >
              <div className="font-semibold">{l.name}</div>
              <div className="text-xs opacity-70">{l.items.length} items{l.budget ? ` · ${l.budget}` : ''}</div>
            </button>
          ))}
        </div>

        <div className="pt-2 flex gap-2">
          <input
            className="input-search flex-1 text-xs py-2"
            placeholder="New list name…"
            value={newListName}
            onChange={(e) => setNewListName(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && addList()}
          />
          <button onClick={addList} className="btn-primary text-xs px-3 py-2">+</button>
        </div>
      </div>

      {/* Items panel */}
      <div className="card p-5 md:col-span-2 space-y-4">
        {list && (
          <>
            <div className="flex items-center justify-between">
              <div>
                <h2 className="font-bold text-lg text-brand-charcoal">{list.name}</h2>
                <div className="text-xs text-brand-muted">{checkedCount}/{list.items.length} items collected</div>
              </div>
              <div className="flex gap-2">
                <button className="btn-secondary text-xs flex items-center gap-1.5">
                  <Share2 size={12} /> Share
                </button>
              </div>
            </div>

            {/* Progress */}
            <div className="w-full bg-brand-stone rounded-full h-1.5">
              <div
                className="bg-brand-forest h-1.5 rounded-full transition-all"
                style={{ width: `${list.items.length ? (checkedCount / list.items.length) * 100 : 0}%` }}
              />
            </div>

            {/* Items */}
            <div className="space-y-2">
              {list.items.map((item) => (
                <div
                  key={item.id}
                  className={cn(
                    'flex items-center gap-3 p-3 rounded-xl transition',
                    item.checked ? 'bg-brand-beige/50 opacity-60' : 'bg-brand-beige'
                  )}
                >
                  <button onClick={() => toggleItem(item.id)}>
                    {item.checked
                      ? <CheckSquare size={18} className="text-brand-forest" />
                      : <Square size={18} className="text-brand-muted" />
                    }
                  </button>
                  <div className="text-lg">{CATEGORY_EMOJIS[item.category]}</div>
                  <div className="flex-1 min-w-0">
                    <div className={cn('font-semibold text-sm', item.checked && 'line-through')}>{item.name}</div>
                    <div className="text-xs text-brand-muted">{item.qty}{item.targetPrice ? ` · ${item.targetPrice}` : ''}</div>
                  </div>
                  <button onClick={() => removeItem(item.id)} className="text-brand-muted hover:text-brand-brick transition">
                    <Trash2 size={14} />
                  </button>
                </div>
              ))}
            </div>

            {/* Add item */}
            <div className="flex gap-2 pt-2">
              <input
                className="input-search flex-1"
                placeholder="Add item (e.g. Amul Butter 500g)…"
                value={newItem}
                onChange={(e) => setNewItem(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && addItem()}
              />
              <button onClick={addItem} className="btn-primary flex items-center gap-1.5">
                <Plus size={16} /> Add
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  )
}
