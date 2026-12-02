import InstagramLogo from "../assets/logo_insta.svg";

// Ícones genéricos por plataforma. O Instagram usa o asset que já existe no projeto.
// Para YouTube, TikTok e LinkedIn, troque pelos SVGs oficiais dos kits de marca
// de cada rede (seguindo as diretrizes de uso de cada uma).
export default function PlatformIcon({ platform, className = "w-6 h-6" }) {
  if (platform === "instagram") {
    return <img src={InstagramLogo} alt="" aria-hidden="true" className={className} />;
  }

  const common = {
    className,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 2,
    strokeLinecap: "round",
    strokeLinejoin: "round",
    "aria-hidden": true,
  };

  if (platform === "youtube") {
    return (
      <svg {...common}>
        <rect x="2.5" y="5.5" width="19" height="13" rx="4" />
        <path d="M10 9.5v5l4.5-2.5z" fill="currentColor" />
      </svg>
    );
  }

  if (platform === "tiktok") {
    return (
      <svg {...common}>
        <path d="M9 18.5a3 3 0 1 1 0-6" />
        <path d="M12 3v12.5a3 3 0 0 1-3 3" />
        <path d="M12 3c.5 2.6 2.4 4.5 5 5" />
      </svg>
    );
  }

  if (platform === "linkedin") {
    return (
      <svg {...common}>
        <rect x="3" y="3" width="18" height="18" rx="3" />
        <path d="M8 10.5V16M8 7.8v.01M12 16v-5.5M12 13c0-1.7 1-2.5 2.2-2.5S16 11.2 16 12.6V16" />
      </svg>
    );
  }

  return null;
}
