import Nango from '@nangohq/frontend';

const NANGO_HOST = import.meta.env.VITE_NANGO_HOST ?? 'http://localhost:3003';
const NANGO_CONNECT_URL = import.meta.env.VITE_NANGO_CONNECT_URL ?? 'http://localhost:3009';

/** Opens Nango's Connect UI in an overlay. `onConnected` gets the new Nango connection ID. */
export function openNangoConnect({ token, onConnected, onClose }) {
  const nango = new Nango({ host: NANGO_HOST, connectSessionToken: token });
  nango.openConnectUI({
    baseURL: NANGO_CONNECT_URL,
    apiURL: NANGO_HOST,
    sessionToken: token,
    onEvent: (event) => {
      if (event.type === 'connect') onConnected(event.payload.connectionId);
      if (event.type === 'close') onClose?.();
    },
  });
}
