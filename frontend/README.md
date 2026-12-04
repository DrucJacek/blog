# Frontend

Statyczna strona wizytówkowa zbudowana w Astro + Tailwind CSS.

## Start lokalny

```bash
npm install
npm run dev
```

Otwórz `http://localhost:4321`.

## Struktura

- `src/pages/index.astro` — strona główna (Hero, O mnie z drzewkiem doświadczenia, Co dalej, Kontakt).
- `src/components/Nav.astro` — nawigacja desktop i mobile.
- `src/components/Hero.astro` — sekcja powitalna.
- `src/components/ExperienceTree.astro` — opis profilu oraz interaktywne drzewko doświadczenia.
- `src/components/Footer.astro` — stopka i linki kontaktowe.

## Build i wdrożenie

```bash
npm run build
```

Wynik trafia do `dist/` jako czysto statyczne pliki HTML/CSS/JS gotowe do wdrożenia na Cloudflare Pages.
