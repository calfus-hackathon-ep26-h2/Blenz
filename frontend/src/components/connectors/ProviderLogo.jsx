import { useState } from 'react';

export default function ProviderLogo({ src, label, size = 28 }) {
  const [failed, setFailed] = useState(false);
  if (!src || failed) {
    return (
      <span className="lg-source-icon" style={{ width: size, height: size }}>
        <i className="bi bi-plug" />
      </span>
    );
  }
  return <img src={src} alt={label} width={size} height={size} className="lg-provider-logo" onError={() => setFailed(true)} />;
}
