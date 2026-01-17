import React from 'react';
import { GlassPanel } from './glass-panel';
import { cn } from '@/lib/utils';

interface CardProps {
  title?: string;
  subtitle?: string;
  className?: string;
  children: React.ReactNode;
  action?: React.ReactNode;
}

export function Card({ title, subtitle, className, children, action }: CardProps) {
  return (
    <GlassPanel className={cn("flex flex-col", className)}>
      {(title || action) && (
        <div className="flex items-center justify-between mb-4 pb-2 border-b border-glass-border/50">
          <div>
            {title && <h3 className="text-lg font-bold text-white tracking-tight">{title}</h3>}
            {subtitle && <p className="text-xs text-gray-400 mt-1">{subtitle}</p>}
          </div>
          {action && <div>{action}</div>}
        </div>
      )}
      <div className="flex-1">
        {children}
      </div>
    </GlassPanel>
  );
}
