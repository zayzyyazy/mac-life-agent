/** API connection status for UI pills and footers. */
export function useApiStatus({ apiOnline, checking, isDemoMode }) {
  if (checking) {
    return {
      status: 'checking',
      label: 'Connecting…',
      pillVariant: 'neutral',
      footer: 'Desktop UI · Connecting…',
    };
  }
  if (apiOnline) {
    return {
      status: 'connected',
      label: 'Backend connected',
      pillVariant: 'connected',
      footer: 'Desktop UI · Backend connected',
    };
  }
  if (isDemoMode) {
    return {
      status: 'demo',
      label: 'Backend offline',
      pillVariant: 'offline',
      footer: 'Desktop UI · Demo data (backend offline)',
    };
  }
  return {
    status: 'offline',
    label: 'Backend offline',
    pillVariant: 'offline',
    footer: 'Desktop UI · Backend offline',
  };
}
