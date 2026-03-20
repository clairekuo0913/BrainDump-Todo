"use client";

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

interface NotionConnectProps {
  isConnected: boolean;
  backendToken: string;
}

export function NotionConnect({ isConnected, backendToken }: NotionConnectProps) {
  const handleConnect = () => {
    window.location.href = `${BACKEND_URL}/api/auth/notion?authorization=Bearer ${encodeURIComponent(backendToken)}`;
  };

  return (
    <div className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Connect to Notion</h2>
      <p className="mt-1 text-sm text-gray-500">
        Allow BrainDump to access your Notion workspace to sync tasks.
      </p>
      <div className="mt-4">
        {isConnected ? (
          <div className="flex items-center gap-2 text-green-600">
            <svg
              className="h-5 w-5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M5 13l4 4L19 7"
              />
            </svg>
            <span className="text-sm font-medium">Notion connected</span>
          </div>
        ) : (
          <button
            onClick={handleConnect}
            className="rounded-md bg-black px-4 py-2 text-sm font-medium text-white hover:bg-gray-800 transition-colors"
          >
            Connect to Notion
          </button>
        )}
      </div>
    </div>
  );
}
