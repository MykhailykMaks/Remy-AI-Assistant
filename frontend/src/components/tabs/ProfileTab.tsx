import React, { useState } from 'react';
import { AddToHomeScreen } from '@/components/modals/AddToHomeScreen';
import { useAppStore } from '@/store/useAppStore';
import { Gift, ChevronRight, ExternalLink, Star, AudioLines, Sun, Moon } from 'lucide-react';
import toast from 'react-hot-toast';
import { REMY_BOT_URL } from '@/remyBot';

export const ProfileTab: React.FC = () => {
  const { user, setActiveTab, theme, setTheme } = useAppStore();

  const [showShortcut, setShowShortcut] = useState(false);
  if (!user) return null;
  const referralCode = user.referral_code;

  return (
    <div className="remy-page">
      <h1 className="remy-page-title">Профіль</h1>

      <section className="copper-panel identity">
        <span>{Array.from(user.full_name?.trim() || 'R')[0]}</span>
        <div><strong>{user.full_name || 'Користувач'}</strong>
          {user.telegram_id !== null && <small>ID {user.telegram_id}</small>}
          <small className="capitalize">Remy {user.plan}</small>
        </div>
      </section>
      <h2 className="group-title">Налаштування</h2>
      <div className="remy-card rows">
        <button className="setting-row" onClick={() => setActiveTab('roles')}>
          <span className="tile"><AudioLines/></span>Характер Remy<ChevronRight/>
        </button>
        <button className="setting-row" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>
          <span className="tile">{theme === 'dark' ? <Moon/> : <Sun/>}</span>Тема
          <small>{theme === 'dark' ? 'Темна' : 'Світла'}</small>
        </button>
        <button className="setting-row" onClick={() => setShowShortcut(true)}>
          <span className="tile"><ExternalLink/></span>На головний екран<ChevronRight/>
        </button>
      </div>
      {showShortcut && <AddToHomeScreen onClose={() => setShowShortcut(false)} />}
      <h2 className="group-title">Акаунт</h2>
      <div className="remy-card rows">
        <button className="setting-row" onClick={() => setActiveTab('premium')}>
          <span className="tile"><Star/></span>Підписка<ChevronRight/>
        </button>
        {REMY_BOT_URL && referralCode && (
          <button type="button" className="setting-row" onClick={async () => {
            try {
              await navigator.clipboard.writeText(`${REMY_BOT_URL}?start=${encodeURIComponent(referralCode)}`);
              toast.success('Посилання скопійовано');
            } catch {
              toast.error('Не вдалося скопіювати посилання');
            }
          }}>
            <span className="tile"><Gift/></span>
            <span className="font-medium">Запросити друга</span><ChevronRight/>
          </button>
        )}
      </div>
    </div>
  );
};
