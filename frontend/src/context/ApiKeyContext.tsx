// frontend/src/context/ApiKeyContext.tsx

"use client";

import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

interface ApiCredentials {
  provider: string;
  model: string;
  apiKey: string;
}

interface ApiKeyContextType {
  credentials: ApiCredentials | null;
  saveCredentials: (credentials: ApiCredentials) => void;
  clearCredentials: () => void;
  hasApiKey: boolean;
}

const ApiKeyContext = createContext<ApiKeyContextType | undefined>(
  undefined,
);

export function ApiKeyProvider({
  children,
}: {
  children: ReactNode;
}) {
  const [credentials, setCredentials] =
    useState<ApiCredentials | null>(null);

  const [cleanupFailed, setCleanupFailed] = useState(false);

  // Remove API keys stored by previous versions of RepoGinie
  useEffect(() => {
    try {
      const keys = Object.keys(localStorage);

      keys.forEach((key) => {
        if (
          key.startsWith("repo-gpt-api-key-") ||
          key === "repo-gpt-last-provider"
        ) {
          localStorage.removeItem(key);
        }
      });
    } catch {
      setCleanupFailed(true);
    }
  }, []);

  // Store credentials in memory
  const saveCredentials = (data: ApiCredentials) => {
    if (!data.apiKey.trim()) {
      throw new Error("API key cannot be empty");
    }

    if (!data.provider.trim() || !data.model.trim()) {
      throw new Error("Provider and model are required");
    }

    setCredentials({
      provider: data.provider.trim(),
      model: data.model.trim(),
      apiKey: data.apiKey.trim(),
    });
  };

  // Clear credentials from memory
  const clearCredentials = () => {
    setCredentials(null);
  };

  const hasApiKey = credentials !== null;

  return (
    <ApiKeyContext.Provider
      value={{
        credentials,
        saveCredentials,
        clearCredentials,
        hasApiKey,
      }}
    >
      {cleanupFailed && (
        <div
          role="alert"
          className="fixed bottom-4 left-4 z-[100] max-w-sm rounded-lg bg-amber-100 p-3 text-sm text-black shadow-lg"
        >
          Unable to remove previously saved API keys. Please clear
          this site's browser storage manually.
        </div>
      )}

      {children}
    </ApiKeyContext.Provider>
  );
}

// Custom hook to access API credentials
export function useApiKey(): ApiKeyContextType {
  const context = useContext(ApiKeyContext);

  if (context === undefined) {
    throw new Error(
      "useApiKey must be used within an ApiKeyProvider",
    );
  }

  return context;
}