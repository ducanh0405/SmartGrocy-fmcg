'use client';

import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import toast, { Toaster } from 'react-hot-toast';

interface Store {
    id: string;
    name: string;
}

interface StoreContextType {
    selectedStore: Store | null;
    setSelectedStore: (store: Store) => void;
    allStores: Store[];
}

const StoreContext = createContext<StoreContextType | undefined>(undefined);

// Hardcoded list of stores from the dataset
const AVAILABLE_STORES = Array.from({ length: 10 }, (_, i) => ({
    id: `STORE${String(i + 1).padStart(4, '0')}`,
    name: `Store ${i + 1} - ${['Hanoi', 'HCM City', 'Da Nang', 'Can Tho', 'Hai Phong', 'Hue', 'Nha Trang', 'Vung Tau', 'Dong Nai', 'Binh Duong'][i]}`
}));

export function StoreProvider({ children }: { children: ReactNode }) {
    const [selectedStore, setSelectedStoreState] = useState<Store | null>(null);

    // Load from local storage on mount
    useEffect(() => {
        const saved = localStorage.getItem('selectedStore');
        if (saved) {
            try {
                setSelectedStoreState(JSON.parse(saved));
            } catch (e) {
                console.error('Failed to parse saved store');
            }
        } else {
            // Default to first store if nothing selected
            setSelectedStoreState(AVAILABLE_STORES[0]);
        }
    }, []);

    const setSelectedStore = (store: Store) => {
        const previousStore = selectedStore;
        setSelectedStoreState(store);
        localStorage.setItem('selectedStore', JSON.stringify(store));

        // Show toast notification (avoid showing on initial load)
        if (previousStore && previousStore.id !== store.id) {
            toast.success(`Switched to ${store.name}`, {
                icon: '🏪',
                duration: 2000,
                position: 'top-right',
            });
        }
    };

    return (
        <StoreContext.Provider value={{ selectedStore, setSelectedStore, allStores: AVAILABLE_STORES }}>
            <Toaster />
            {children}
        </StoreContext.Provider>
    );
}

export function useStore() {
    const context = useContext(StoreContext);
    if (context === undefined) {
        throw new Error('useStore must be used within a StoreProvider');
    }
    return context;
}
