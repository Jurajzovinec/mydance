export interface Category {
  id: string;
  label: string;
  color: string;
}

export interface Palette {
  bg: string; // rámeček karty + silueta
  tint: string; // podklad karty
  text: string; // názov na podklade
  sil: number; // nepriehľadnosť siluety (0–1)
}

/** Spoločné pre kartu aj jej pod-body: názov, preklad v zátvorke, odkaz, ✨.
 *  Na kartu ide len `name`; zvyšok zostáva v db.json ako dáta. */
export interface Inline {
  name: string;
  translation: string | null;
  link: string | null;
  starred: boolean;
}

export interface Detail extends Inline {}

export interface Card extends Inline {
  id: string;
  /** Pod-body z Basics.md – len dáta, na kartu sa nekreslia. */
  details: Detail[];
}

export interface CategoryDB {
  id: string;
  name: string; // nadpis v Basics.md
  label: string;
  color: string;
  cards: Card[];
}

export interface DB {
  version: 1;
  source: string;
  categories: CategoryDB[];
}
