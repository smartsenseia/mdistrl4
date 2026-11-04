// src/app/CameraCard.tsx
// (se mover para src/features/camera/components/, ajuste o import no Sidebar)
import { useEffect, useRef, useState } from "react";

type Status = "loading" | "connected" | "error";

interface CameraCardProps {
  /** Rota do endpoint MJPEG no FastAPI */
  path?: string;
  /** Token JWT, se o endpoint for protegido (<img> não envia header Authorization) */
  token?: string | null;
  title?: string;
  /** Tentativas automáticas de reconexão antes de desistir */
  maxRetries?: number;
  /** Modo compacto (sidebar recolhida, ~52px) */
  compact?: boolean;
}

// Em dev, deixe VITE_API_URL vazio e use o proxy do Vite (/api -> FastAPI).
// Em produção, se o backend estiver em outro domínio, defina VITE_API_URL no .env.production
const API_BASE = import.meta.env.VITE_API_URL ?? "";

export default function CameraCard({
  path = "/api/v1/endpoints/camera/video",
  token,
  title = "Câmera Hikvision",
  maxRetries = 5,
  compact = false,
}: CameraCardProps) {
  const [status, setStatus] = useState<Status>("loading");
  const [attempt, setAttempt] = useState(0);
  const imgRef = useRef<HTMLImageElement>(null);

  // "t" força uma conexão nova a cada tentativa
  const params = new URLSearchParams({ t: String(attempt) });
  if (token) params.set("token", token);
  const src = `${API_BASE}${path}?${params.toString()}`;

  // O Chrome nem sempre dispara onLoad em stream MJPEG:
  // verifica se o primeiro frame chegou (naturalWidth > 0)
  useEffect(() => {
    setStatus("loading");

    const poll = setInterval(() => {
      if (imgRef.current && imgRef.current.naturalWidth > 0) {
        setStatus("connected");
        clearInterval(poll);
      }
    }, 300);

    const timeout = setTimeout(() => {
      if (!imgRef.current || imgRef.current.naturalWidth === 0) handleError();
    }, 10000);

    return () => {
      clearInterval(poll);
      clearTimeout(timeout);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [src]);

  // Ao desmontar, fecha a conexão do stream
  useEffect(() => {
    const img = imgRef.current;
    return () => {
      if (img) img.src = "";
    };
  }, []);

  function handleError() {
    setStatus("error");
    if (attempt < maxRetries) {
      setTimeout(() => setAttempt((a) => a + 1), 3000);
    }
  }

  const overlay: React.CSSProperties = {
    position: "absolute",
    inset: 0,
    display: "flex",
    flexDirection: "column",
    gap: 8,
    alignItems: "center",
    justifyContent: "center",
    textAlign: "center",
    padding: compact ? 0 : 8,
    color: "white",
    opacity: 0.7,
    fontSize: compact ? 14 : 12,
    zIndex: 1,
  };

  return (
    <div
      title={title}
      style={{
        width: "100%",
        height: "100%",
        position: "relative",
        overflow: "hidden",
        borderRadius: 10,
        background: "#111827",
        border: "1px solid rgba(255,255,255,0.10)",
      }}
    >
      {status === "loading" && (
        <div style={overlay}>{compact ? "…" : "Conectando à câmera..."}</div>
      )}

      {status === "error" && (
        <div style={overlay}>
          {compact ? (
            "⚠"
          ) : (
            <>
              <span>
                {attempt < maxRetries
                  ? `Câmera indisponível — tentando de novo (${attempt + 1}/${maxRetries})`
                  : "Câmera indisponível"}
              </span>
              {attempt >= maxRetries && (
                <button
                  type="button"
                  onClick={() => setAttempt(0)}
                  style={{
                    padding: "4px 10px",
                    borderRadius: 6,
                    border: "1px solid rgba(255,255,255,0.3)",
                    background: "transparent",
                    color: "white",
                    cursor: "pointer",
                    fontSize: 11,
                  }}
                >
                  Reconectar
                </button>
              )}
            </>
          )}
        </div>
      )}

      <img
        key={src}
        ref={imgRef}
        src={src}
        alt={title}
        onLoad={() => setStatus("connected")}
        onError={handleError}
        style={{
          width: "100%",
          height: "100%",
          objectFit: "cover",
          display: status === "error" ? "none" : "block",
        }}
      />

      {status === "connected" &&
        (compact ? (
          <div
            style={{
              position: "absolute",
              top: 4,
              right: 4,
              width: 8,
              height: 8,
              borderRadius: "50%",
              background: "#dc2626",
              boxShadow: "0 0 4px rgba(220,38,38,0.9)",
            }}
          />
        ) : (
          <div
            style={{
              position: "absolute",
              top: 6,
              right: 6,
              padding: "2px 6px",
              borderRadius: 4,
              background: "rgba(220,38,38,0.85)",
              color: "white",
              fontSize: 10,
              fontWeight: 700,
            }}
          >
            ● LIVE
          </div>
        ))}
    </div>
  );
}