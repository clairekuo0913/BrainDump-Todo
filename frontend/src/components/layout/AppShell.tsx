"use client";

import { useState, useCallback, useRef, useEffect } from "react";
import { DashboardTabs } from "@/components/dashboard";
import { ChatPanel } from "@/components/chat";

export function AppShell({ children }: { children: React.ReactNode }) {
  const [splitPercent, setSplitPercent] = useState(55);
  const [isDragging, setIsDragging] = useState(false);
  const [isMobile, setIsMobile] = useState(false);
  const [mobileView, setMobileView] = useState<"dashboard" | "chat">("dashboard");
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const check = () => setIsMobile(window.innerWidth < 768);
    check();
    window.addEventListener("resize", check);
    return () => window.removeEventListener("resize", check);
  }, []);

  const handleMouseDown = useCallback(() => {
    setIsDragging(true);
  }, []);

  useEffect(() => {
    if (!isDragging) return;

    const handleMouseMove = (e: MouseEvent) => {
      if (!containerRef.current) return;
      const rect = containerRef.current.getBoundingClientRect();
      const percent = ((e.clientY - rect.top) / rect.height) * 100;
      setSplitPercent(Math.min(Math.max(percent, 25), 75));
    };

    const handleMouseUp = () => setIsDragging(false);

    window.addEventListener("mousemove", handleMouseMove);
    window.addEventListener("mouseup", handleMouseUp);
    return () => {
      window.removeEventListener("mousemove", handleMouseMove);
      window.removeEventListener("mouseup", handleMouseUp);
    };
  }, [isDragging]);

  if (isMobile) {
    return (
      <div className="flex flex-col h-screen">
        {/* Mobile tab bar */}
        <div className="flex border-b border-gray-200 bg-white">
          <button
            onClick={() => setMobileView("dashboard")}
            className={`flex-1 py-3 text-sm font-medium text-center ${
              mobileView === "dashboard" ? "text-blue-600 border-b-2 border-blue-600" : "text-gray-500"
            }`}
          >
            Dashboard
          </button>
          <button
            onClick={() => setMobileView("chat")}
            className={`flex-1 py-3 text-sm font-medium text-center ${
              mobileView === "chat" ? "text-blue-600 border-b-2 border-blue-600" : "text-gray-500"
            }`}
          >
            Chat
          </button>
        </div>
        <div className="flex-1 overflow-hidden">
          {mobileView === "dashboard" ? (
            <div className="h-full overflow-y-auto">
              <DashboardTabs />
              {children}
            </div>
          ) : (
            <ChatPanel />
          )}
        </div>
      </div>
    );
  }

  return (
    <div ref={containerRef} className="flex flex-col h-screen select-none">
      {/* Dashboard (top) */}
      <div style={{ height: `${splitPercent}%` }} className="overflow-y-auto bg-white">
        <DashboardTabs />
        {children}
      </div>

      {/* Resize handle */}
      <div
        onMouseDown={handleMouseDown}
        className={`h-1.5 cursor-row-resize flex-shrink-0 transition ${
          isDragging ? "bg-blue-400" : "bg-gray-200 hover:bg-gray-300"
        }`}
      />

      {/* Chat (bottom) */}
      <div style={{ height: `${100 - splitPercent}%` }} className="overflow-hidden">
        <ChatPanel />
      </div>
    </div>
  );
}
