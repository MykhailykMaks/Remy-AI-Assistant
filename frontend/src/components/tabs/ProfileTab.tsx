import React from 'react';
import { useAppStore } from '@/store/useAppStore';
import { User, Shield, CreditCard, Settings } from 'lucide-react';

export const ProfileTab: React.FC = () => {
  const { user } = useAppStore();

  if (!user) return null;

  return (
    <div className="flex flex-col h-full px-5 pt-8 pb-4 gap-6 animate-fade-in">
      <h1 className="text-2xl font-bold text-text-primary">Мій Профіль</h1>

      <div className="flex items-center gap-4 bg-bg-secondary p-5 rounded-3xl border border-border shadow-sm">
        <div className="w-14 h-14 rounded-full bg-accent/20 flex items-center justify-center">
          <User className="w-7 h-7 text-accent" />
        </div>
        <div className="flex flex-col">
          <span className="text-lg font-bold text-text-primary">{user.full_name || 'Користувач'}</span>
          <span className="text-xs text-text-muted">ID: {user.telegram_id}</span>
        </div>
      </div>

      <div className="flex flex-col gap-3">
        <button className="flex items-center gap-4 bg-bg-secondary p-4 rounded-2xl border border-border active:scale-95 transition-all">
          <Shield className="w-5 h-5 text-accent" />
          <span className="font-medium">Конфіденційність</span>
        </button>
        <button className="flex items-center gap-4 bg-bg-secondary p-4 rounded-2xl border border-border active:scale-95 transition-all">
          <CreditCard className="w-5 h-5 text-accent" />
          <span className="font-medium">Способи оплати</span>
        </button>
        <button className="flex items-center gap-4 bg-bg-secondary p-4 rounded-2xl border border-border active:scale-95 transition-all">
          <Settings className="w-5 h-5 text-accent" />
          <span className="font-medium">Налаштування додатку</span>
        </button>
      </div>
    </div>
  );
};
