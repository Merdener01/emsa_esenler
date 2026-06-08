// Global state via Zustand
import { create } from "zustand";
import { persist } from "zustand/middleware";

interface UserStore {
  pseudonym: string | null;
  lang: "tr" | "en";
  setPseudonym: (p: string) => void;
  setLang: (l: "tr" | "en") => void;
  logout: () => void;
}

export const useUserStore = create<UserStore>()(
  persist(
    (set) => ({
      pseudonym: null,
      lang: "tr",
      setPseudonym: (pseudonym) => set({ pseudonym }),
      setLang: (lang) => set({ lang }),
      logout: () => set({ pseudonym: null }),
    }),
    { name: "emsa-user" }
  )
);
