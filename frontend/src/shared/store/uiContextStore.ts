import { create } from 'zustand';

/**
 * UI context pointer for an inspected citation.
 * Holds only reference pointers + display snippet from the active turn; never acts as server cache.
 */
export interface ActiveCitationPointer {
  documentId: string;
  sourceSha256: string;
  evidenceId: string;
  page: number;
  kind: 'text' | 'visual';
  excerpt?: string | null;
  elementId?: string | null;
  bbox?: [number, number, number, number] | null;
  pageWidth?: number | null;
  pageHeight?: number | null;
}

export const NEW_CONVERSATION_DRAFT_KEY = '__new__';

/**
 * Zustand store strictly restricted to UI pointers & transient navigation context
 * (frontend_architecture.md §22.2).
 *
 * Invariant: NO server entities (documents, turns, tickets, history) live here,
 * and NOTHING is persisted to localStorage, sessionStorage, or IndexedDB.
 */
export interface UiContextState {
  activeConversationId: string | null;
  selectedEquipmentId: string;
  activeCitation: ActiveCitationPointer | null;
  contextPanelOpen: boolean;
  mobileNavOpen: boolean;
  highContrast: boolean;
  composerDrafts: Record<string, string>;
  scrollPositions: Record<string, number>;

  setActiveConversationId: (id: string | null) => void;
  setSelectedEquipmentId: (id: string) => void;
  openCitation: (citation: ActiveCitationPointer) => void;
  closeCitation: () => void;
  setContextPanelOpen: (open: boolean) => void;
  setMobileNavOpen: (open: boolean) => void;
  setHighContrast: (enabled: boolean) => void;
  setComposerDraft: (conversationKey: string, text: string) => void;
  clearComposerDraft: (conversationKey: string) => void;
  setScrollPosition: (key: string, offset: number) => void;
  resetSessionUi: () => void;
}

export const useUiContextStore = create<UiContextState>((set) => ({
  activeConversationId: null,
  selectedEquipmentId: '',
  activeCitation: null,
  contextPanelOpen: false,
  mobileNavOpen: false,
  highContrast: false,
  composerDrafts: {},
  scrollPositions: {},

  setActiveConversationId: (id) =>
    set({
      activeConversationId: id,
      activeCitation: null,
      contextPanelOpen: false,
    }),

  setSelectedEquipmentId: (id) => set({ selectedEquipmentId: id }),

  openCitation: (citation) =>
    set({
      activeCitation: citation,
      contextPanelOpen: true,
    }),

  closeCitation: () =>
    set({
      activeCitation: null,
      contextPanelOpen: false,
    }),

  setContextPanelOpen: (open) => set({ contextPanelOpen: open }),

  setMobileNavOpen: (open) => set({ mobileNavOpen: open }),

  setHighContrast: (enabled) => set({ highContrast: enabled }),

  setComposerDraft: (conversationKey, text) =>
    set((state) => ({
      composerDrafts: {
        ...state.composerDrafts,
        [conversationKey]: text,
      },
    })),

  clearComposerDraft: (conversationKey) =>
    set((state) => {
      const { [conversationKey]: _removed, ...rest } = state.composerDrafts;
      return { composerDrafts: rest };
    }),

  setScrollPosition: (key, offset) =>
    set((state) => ({
      scrollPositions: {
        ...state.scrollPositions,
        [key]: offset,
      },
    })),

  resetSessionUi: () =>
    set((state) => ({
      activeConversationId: null,
      selectedEquipmentId: '',
      activeCitation: null,
      contextPanelOpen: false,
      mobileNavOpen: false,
      composerDrafts: {},
      scrollPositions: {},
      // Non-sensitive display preference preserved across logout (frontend_architecture.md §22.4.1)
      highContrast: state.highContrast,
    })),
}));
