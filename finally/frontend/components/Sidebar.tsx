import React from "react";

export interface SidebarProps {
  title?: string;
  children?: React.ReactNode;
}

export function Sidebar({ title = "Watchlist", children }: SidebarProps) {
  return (
    <aside
      data-testid="sidebar"
      className="flex h-full w-72 flex-col border-r border-gray-800 bg-gray-950 text-gray-100"
    >
      <div className="border-b border-gray-800 px-4 py-3 text-sm font-semibold uppercase tracking-wide text-gray-400">
        {title}
      </div>
      <div className="flex-1 overflow-y-auto">{children}</div>
    </aside>
  );
}

export default Sidebar;