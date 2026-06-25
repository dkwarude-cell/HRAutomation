import { useToastStore, ToastType } from '@/store/useToastStore';

interface ToastOptions {
  title: string;
  message?: string;
  duration?: number;
}

export function useToast() {
  const { addToast } = useToastStore();

  const toast = (type: ToastType, options: ToastOptions | string) => {
    if (typeof options === 'string') {
      addToast({ type, title: options });
    } else {
      addToast({ type, ...options });
    }
  };

  return {
    success: (options: ToastOptions | string) => toast('success', options),
    error: (options: ToastOptions | string) => toast('error', options),
    info: (options: ToastOptions | string) => toast('info', options),
    warning: (options: ToastOptions | string) => toast('warning', options),
  };
}
