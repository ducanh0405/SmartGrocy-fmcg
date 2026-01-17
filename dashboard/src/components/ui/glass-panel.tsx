import React from 'react';
import { cn } from '@/lib/utils'; // Assuming cn utility exists, if not I'll create it or use clsx directly

interface GlassPanelProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
  variant?: 'default' | 'scanner' | 'alert';
}

export function GlassPanel({ className, children, variant = 'default', ...props }: GlassPanelProps) {
  return (
    <div 
      className={`glass-panel p-6 ${className || ''}`} 
      {...props}
    >
      {/* Decorative Scanner Line (Cosmic Effect) */}
      {variant === 'scanner' && (
        <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-transparent via-neon-cyan to-transparent opacity-50 animate-pulse" />
      )}
      
      {children}
    </div>
  );
}
