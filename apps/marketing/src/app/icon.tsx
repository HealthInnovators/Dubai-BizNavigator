import { ImageResponse } from "next/og";

export const size = {
  width: 32,
  height: 32,
};
export const contentType = "image/png";

export default function Icon() {
  return new ImageResponse(
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        background: "#0B172A",
        borderRadius: "7px",
        color: "#D9B764",
        fontSize: "15px",
        fontWeight: 800,
        fontFamily: "sans-serif",
        letterSpacing: "-0.04em",
      }}
    >
      BN
    </div>,
    {
      ...size,
    }
  );
}
