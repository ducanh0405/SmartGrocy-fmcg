import React from 'react';
import { cn } from '@/lib/utils';
import { Loader2 } from 'lucide-react';

interface NeonButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'danger';
  size?: 'sm' | 'md' | 'lg';
  isLoading?: boolean;
  glow?: boolean;
}

export function NeonButton({ 
  className, 
  variant = 'primary', 
  size = 'md', 
  isLoading = false,
  glow = true,
  children,
  ...props 
}: NeonButtonProps) {
  
  const variants = {
    primary: "bg-neon-cyan/10 text-neon-cyan border-neon-cyan hover:bg-neon-cyan hover:text-black",
    secondary: "bg-neon-purple/10 text-neon-purple border-neon-purple hover:bg-neon-purple hover:text-white",
    danger: "bg-red-500/10 text-red-500 border-red-500 hover:bg-red-500 hover:text-white"
  };

  const sizes = {
    sm: "h-8 px-3 text-xs",
    md: "h-10 px-4 text-sm",
    lg: "h-12 px-6 text-base"
  };

  return (
    <button
      className={cn(
        "relative inline-flex items-center justify-center rounded-md border font-mono font-medium transition-all duration-300 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-space-950 disabled:opacity-50 disabled:pointer-events-none",
        variants[variant],
        sizes[size],
        glow && "hover:shadow-[0_0_20px_rgba(var(--neon-color),0.5)]", // Dynamic glow needs specific CSS handling or specific tailwind classes
        glow && variant === 'primary' && "hover:shadow-[0_0_20px_#00F3FF]",
        glow && variant === 'secondary' && "hover:shadow-[0_0_20px_#7000FF]",
        className
      )}
      disabled={isLoading}
      {...props}
    >
      {isLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
      {children}
    </button>
  );
}
