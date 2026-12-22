"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
// Migration only. Never read credential values or clear unrelated site data.
function removeLegacyKeys(): boolean {
  try {
    const storage = window.localStorage;
    for (const key of Object.keys(storage)) {
      if (key.startsWith("repo-gpt-api-key-") || key === "repo-gpt-last-provider") {
        storage.removeItem(key);
      }
    }
    return true;
  } catch {
    return false;
  }
}


interface ApiCredentials {
  provider: string;
  model: string;
  apiKey: string;
  embedProvider: string;
  embedKey: string;
}

interface ApiKeyContextType {
  credentials: ApiCredentials | null;
  hasApiKey: boolean;
  saveCredentials: (data: ApiCredentials) => void;
  clearCredentials: () => void;
}

const ApiKeyContext = createContext<ApiKeyContextType | undefined>(undefined);

export function ApiKeyProvider({ children }: { children: ReactNode }) {
  const [credentials, setCredentials] = useState<ApiCredentials | null>(null);
  const [cleanupFailed, setCleanupFailed] = useState(false);

  useEffect(() => {
    if (!removeLegacyKeys()) setCleanupFailed(true);
  }, []);

  return (
    <ApiKeyContext.Provider
      value={{
        credentials,
        hasApiKey: credentials !== null,
        saveCredentials: setCredentials,
        clearCredentials: () => setCredentials(null),
      }}
    >
      {cleanupFailed && (
        <p role="alert" className="fixed bottom-4 left-4 z-[100] max-w-sm rounded-lg bg-amber-100 p-3 text-sm text-black">
          Could not remove old saved keys. Clear this site's storage manually.
        </p>
      )}
      {children}
    </ApiKeyContext.Provider>
  );
}

export function useApiKey() {
  const context = useContext(ApiKeyContext);
  if (context === undefined) {
    throw new Error("useApiKey requires an ApiKeyProvider");
  }
  return context;
}
