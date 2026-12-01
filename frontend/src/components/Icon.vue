<script setup>
import { computed } from 'vue'
import { MapPin, Compass, Ticket, Wallet, Store, Package, ChartNoAxesCombined, ChevronRight, ChevronDown, ArrowLeft, ArrowUpRight, Plus, Search, RefreshCw, Check, X, LocateFixed, Coffee, Utensils, ShoppingBag, Sparkles, Clock, ShieldCheck, CircleAlert, Settings, LogOut, Menu, Copy, Pencil, Trash2, SlidersHorizontal, Leaf, Gift, Info } from '@lucide/vue'
const props = defineProps({ name: { type: String, default: 'compass' }, size: { type: [Number, String], default: 20 }, strokeWidth: { type: [Number, String], default: 1.8 } })
const icons = { 'map-pin': MapPin, compass: Compass, ticket: Ticket, wallet: Wallet, store: Store, package: Package, chart: ChartNoAxesCombined, 'chevron-right': ChevronRight, 'chevron-down': ChevronDown, 'arrow-left': ArrowLeft, 'arrow-up-right': ArrowUpRight, plus: Plus, search: Search, refresh: RefreshCw, check: Check, close: X, location: LocateFixed, coffee: Coffee, utensils: Utensils, 'shopping-bag': ShoppingBag, sparkles: Sparkles, clock: Clock, shield: ShieldCheck, 'alert-circle': CircleAlert, settings: Settings, logout: LogOut, menu: Menu, copy: Copy, edit: Pencil, trash: Trash2, filter: SlidersHorizontal, leaf: Leaf, gift: Gift, info: Info }
const icon = computed(() => icons[props.name] || Compass)
</script>
<template><component :is="icon" :size="size" :stroke-width="strokeWidth" aria-hidden="true" class="app-icon" /></template>
