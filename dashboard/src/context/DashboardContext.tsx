import { createContext, useContext, useState, ReactNode } from 'react';

interface DashboardContextType {
    selectedStore: string;
    setSelectedStore: (store: string) => void;
    searchQuery: string;
    setSearchQuery: (query: string) => void;
    notifications: Notification[];
    markAsRead: (id: number) => void;
}

export interface Notification {
    id: number;
    title: string;
    message: string;
    time: string;
    read: boolean;
    type: 'alert' | 'info' | 'success';
}

const DashboardContext = createContext<DashboardContextType | undefined>(undefined);

export function DashboardProvider({ children }: { children: ReactNode }) {
    const [selectedStore, setSelectedStore] = useState<string>('All Locations');
    const [searchQuery, setSearchQuery] = useState<string>('');
    const [notifications, setNotifications] = useState<Notification[]>([
        { id: 1, title: 'Stockout Alert', message: 'Cooking Oil (1L) is out of stock', time: '10m ago', read: false, type: 'alert' },
        { id: 2, title: 'Price Optimization', message: 'New pricing recommendations available', time: '1h ago', read: false, type: 'info' },
        { id: 3, title: 'System Update', message: 'Dashboard data synced successfully', time: '2h ago', read: true, type: 'success' },
    ]);

    const markAsRead = (id: number) => {
        setNotifications(prev => prev.map(n => n.id === id ? { ...n, read: true } : n));
    };

    return (
        <DashboardContext.Provider value={{
            selectedStore,
            setSelectedStore,
            searchQuery,
            setSearchQuery,
            notifications,
            markAsRead,
        }}>
            {children}
        </DashboardContext.Provider>
    );
}

export function useDashboard() {
    const context = useContext(DashboardContext);
    if (context === undefined) {
        throw new Error('useDashboard must be used within a DashboardProvider');
    }
    return context;
}
