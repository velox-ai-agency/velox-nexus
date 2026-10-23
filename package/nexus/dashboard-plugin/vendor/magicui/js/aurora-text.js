"use client";
import React, { memo } from "react";
const AuroraText = memo(
  ({
    children,
    className = "",
    colors = ["#FF0080", "#7928CA", "#0070F3", "#38bdf8"],
    speed = 1
  }) => {
    const gradientStyle = {
      backgroundImage: `linear-gradient(135deg, ${colors.join(", ")}, ${colors[0]})`,
      WebkitBackgroundClip: "text",
      WebkitTextFillColor: "transparent",
      animationDuration: `${10 / speed}s`
    };
    return /* @__PURE__ */ React.createElement("span", { className: `relative inline-block ${className}` }, /* @__PURE__ */ React.createElement("span", { className: "sr-only" }, children), /* @__PURE__ */ React.createElement(
      "span",
      {
        className: "animate-aurora relative bg-size-[200%_auto] bg-clip-text text-transparent",
        style: gradientStyle,
        "aria-hidden": "true"
      },
      children
    ));
  }
);
AuroraText.displayName = "AuroraText";
export {
  AuroraText
};
