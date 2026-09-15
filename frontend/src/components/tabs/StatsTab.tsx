import React from 'react';
import { useAppStore } from '@/store/useAppStore';
import { Zap, Activity, BarChart2 } from 'lucide-react';

export const StatsTab: React.FC = () => {
  const { user } = useAppStore();

  if (!user) return null;

  const maxBalance = user.plan === 'free' ? 100 : user.plan === 'plus' ? 500 : 2000;
  const balance = user.neuron_balance ?? 0;
  const used = Math.max(0, maxBalance - balance);

  return (
    <div className="flex flex-col h-full px-5 pt-8 pb-4 gap-6 animate-fade-in">
      <h1 className="text-2xl font-bold text-text-primary">Статистика</h1>

      <div className="grid grid-cols-2 gap-4">
        {/* Usage Card */}
        <div className="bg-bg-secondary p-4 rounded-3xl border border-border flex flex-col gap-2 shadow-sm">
          <div className="w-10 h-10 rounded-full bg-accent/10 flex items-center justify-center">
            <BarChart2 className="w-5 h-5 text-accent" />
          </div>
          <span className="text-sm text-text-muted">Використано</span>
          <span className="text-xl font-bold text-text-primary">{used} ⚡</span>
        </div>

        {/* Remaining Card */}
        <div className="bg-bg-secondary p-4 rounded-3xl border border-border flex flex-col gap-2 shadow-sm">
          <div className="w-10 h-10 rounded-full bg-accent/10 flex items-center justify-center">
            <Zap className="w-5 h-5 text-accent" />
          </div>
          <span className="text-sm text-text-muted">Залишок</span>
          <span className="text-xl font-bold text-text-primary">{balance} ⚡</span>
        </div>

        {/* Plan Card */}
        <div className="bg-bg-secondary p-4 rounded-3xl border border-border flex flex-col gap-2 shadow-sm col-span-2">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-bg-primary flex items-center justify-center">
              <Activity className="w-5 h-5 text-accent" />
            </div>
            <div className="flex flex-col">
              <span className="text-sm text-text-muted">Поточний план</span>
              <span className="font-bold text-text-primary uppercase">{user.plan || 'FREE'}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
