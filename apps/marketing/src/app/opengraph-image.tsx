import { ImageResponse } from "next/og";

export const alt = "Dubai BizNavigator — From business idea to Dubai establishment";
export const size = {
  width: 1200,
  height: 630,
};
export const contentType = "image/png";

export default function OpenGraphImage() {
  return new ImageResponse(
    <div
      style={{
        height: "100%",
        width: "100%",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        background: "linear-gradient(135deg, #0B172A 0%, #10203B 58%, #162B4E 100%)",
        color: "#FCFBF8",
        padding: "64px",
        fontFamily: "sans-serif",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: "16px" }}>
        <div
          style={{
            width: "44px",
            height: "44px",
            borderRadius: "10px",
            background: "linear-gradient(135deg, #C29B40 0%, #D9B764 100%)",
            color: "#0B172A",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontWeight: 800,
            fontSize: "20px",
          }}
        >
          BN
        </div>
        <span
          style={{
            fontSize: "26px",
            fontWeight: 700,
            letterSpacing: "-0.02em",
            color: "#FCFBF8",
          }}
        >
          Dubai BizNavigator
        </span>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: "20px", maxWidth: "920px" }}>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "10px",
            fontSize: "18px",
            fontWeight: 600,
            color: "#D9B764",
            textTransform: "uppercase",
            letterSpacing: "0.08em",
          }}
        >
          Agentic AI Business Establishment Platform
        </div>
        <div
          style={{
            fontSize: "58px",
            fontWeight: 800,
            lineHeight: 1.12,
            letterSpacing: "-0.03em",
            color: "#FCFBF8",
          }}
        >
          Your Smarter Path to Starting a Business in Dubai.
        </div>
        <div
          style={{
            fontSize: "24px",
            lineHeight: 1.45,
            color: "#CBD5E1",
            maxWidth: "840px",
          }}
        >
          Coordinated guidance for Mainland and Free Zone licensing, official regulatory research,
          documentation preparation, and banking readiness.
        </div>
      </div>

      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          borderTop: "1px solid rgba(255,255,255,0.14)",
          paddingTop: "24px",
          fontSize: "18px",
          color: "#94A3B8",
        }}
      >
        <span>Mainland vs Free Zone • Activity Strategy • Banking & Compliance Readiness</span>
        <span style={{ color: "#2DA6A0", fontWeight: 600 }}>bnav.site</span>
      </div>
    </div>,
    {
      ...size,
    }
  );
}
