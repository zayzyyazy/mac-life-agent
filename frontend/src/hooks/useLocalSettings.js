import { useCallback, useState } from 'react';

const KEYS = {
  onboarding: 'mla_onboarding_complete',
  primaryUse: 'mla_primary_use',
  mission: 'mla_default_mission',
  apiUrl: 'mla_api_url',
  demoWorkspaces: 'mla_demo_workspaces',
  theme: 'mla_theme_pref',
};

function read(key, fallback) {
  try {
    const v = localStorage.getItem(key);
    if (v == null) return fallback;
    return JSON.parse(v);
  } catch {
    return fallback;
  }
}

function write(key, value) {
  localStorage.setItem(key, JSON.stringify(value));
}

export function useLocalSettings() {
  const [onboardingComplete, setOnboardingComplete] = useState(
    () => read(KEYS.onboarding, false) === true
  );
  const [primaryUse, setPrimaryUse] = useState(() => read(KEYS.primaryUse, 'build'));
  const [defaultMission, setDefaultMission] = useState(
    () => read(KEYS.mission, '') || ''
  );
  const [apiUrl, setApiUrlState] = useState(
    () => read(KEYS.apiUrl, '') || import.meta.env.VITE_API_URL || 'http://127.0.0.1:8787'
  );
  const [demoWorkspaces, setDemoWorkspaces] = useState(
    () => read(KEYS.demoWorkspaces, null)
  );
  const [themePref, setThemePref] = useState(() => read(KEYS.theme, 'system'));

  const completeOnboarding = useCallback((data) => {
    if (data.primaryUse) {
      write(KEYS.primaryUse, data.primaryUse);
      setPrimaryUse(data.primaryUse);
    }
    if (data.mission) {
      write(KEYS.mission, data.mission);
      setDefaultMission(data.mission);
    }
    if (data.demoWorkspaces) {
      write(KEYS.demoWorkspaces, data.demoWorkspaces);
      setDemoWorkspaces(data.demoWorkspaces);
    }
    write(KEYS.onboarding, true);
    setOnboardingComplete(true);
  }, []);

  const resetOnboarding = useCallback(() => {
    localStorage.removeItem(KEYS.onboarding);
    setOnboardingComplete(false);
  }, []);

  const setApiUrl = useCallback((url) => {
    write(KEYS.apiUrl, url);
    setApiUrlState(url);
  }, []);

  const clearDemoData = useCallback(() => {
    localStorage.removeItem(KEYS.demoWorkspaces);
    setDemoWorkspaces(null);
  }, []);

  return {
    onboardingComplete,
    primaryUse,
    defaultMission,
    apiUrl,
    demoWorkspaces,
    themePref,
    setThemePref: (t) => {
      write(KEYS.theme, t);
      setThemePref(t);
    },
    completeOnboarding,
    resetOnboarding,
    setApiUrl,
    clearDemoData,
    setDemoWorkspaces: (ws) => {
      write(KEYS.demoWorkspaces, ws);
      setDemoWorkspaces(ws);
    },
  };
}
