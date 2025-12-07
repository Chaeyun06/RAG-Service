# 🏗️ Theme System Architecture

## Overview Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         APPLICATION                              │
│                                                                  │
│  ┌────────────────────────────────────────────────────────┐    │
│  │                    App.tsx                              │    │
│  │                                                         │    │
│  │  ┌──────────────────────────────────────────────────┐ │    │
│  │  │           ThemeProvider                           │ │    │
│  │  │  (Wraps entire application)                       │ │    │
│  │  │                                                    │ │    │
│  │  │  ┌──────────────────────────────────────────┐    │ │    │
│  │  │  │      Theme Context State                  │    │ │    │
│  │  │  │                                           │    │ │    │
│  │  │  │  • theme: "light" | "dark" | "system"   │    │ │    │
│  │  │  │  • actualTheme: "light" | "dark"         │    │ │    │
│  │  │  │  • setTheme: (theme) => void             │    │ │    │
│  │  │  └──────────────────────────────────────────┘    │ │    │
│  │  │                                                    │ │    │
│  │  │  Effects:                                          │ │    │
│  │  │  • Listens to localStorage                        │ │    │
│  │  │  • Detects system preference                      │ │    │
│  │  │  • Updates DOM classes (.dark)                    │ │    │
│  │  │  • Monitors system theme changes                  │ │    │
│  │  └──────────────────────────────────────────────────┘ │    │
│  │                                                         │    │
│  │  ┌──────────────────────────────────────────────────┐ │    │
│  │  │           Application Components                  │ │    │
│  │  │                                                    │ │    │
│  │  │  • Navbar (with ThemeToggle)                      │ │    │
│  │  │  • Login Page (with ThemeToggle)                  │ │    │
│  │  │  • Dashboard                                       │ │    │
│  │  │  • Project Pages                                   │ │    │
│  │  │  • All other components                            │ │    │
│  │  └──────────────────────────────────────────────────┘ │    │
│  └────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

---

## Data Flow Diagram

```
User Interaction
      │
      ▼
┌─────────────────┐
│  ThemeToggle    │ ◄── User clicks sun/moon icon
│   Component     │
└────────┬────────┘
         │
         │ setTheme("light" | "dark" | "system")
         │
         ▼
┌─────────────────────┐
│   ThemeContext      │
│   State Update      │
└──────────┬──────────┘
           │
           ├─────────────────────────────────────┐
           │                                     │
           ▼                                     ▼
    ┌──────────────┐                    ┌──────────────┐
    │ localStorage │                    │  DOM Update  │
    │   Save       │                    │  Add/Remove  │
    │  "theme"     │                    │  .dark class │
    └──────────────┘                    └──────┬───────┘
                                               │
                                               ▼
                                        ┌──────────────┐
                                        │ CSS Variables│
                                        │   Applied    │
                                        │              │
                                        │ :root { }    │
                                        │ .dark { }    │
                                        └──────┬───────┘
                                               │
                                               ▼
                                        ┌──────────────┐
                                        │  All Comps   │
                                        │  Re-render   │
                                        │  New Colors  │
                                        └──────────────┘
```

---

## Component Hierarchy

```
App.tsx
└── ThemeProvider
    └── TooltipProvider
        └── BrowserRouter
            └── AuthProvider
                ├── Login Page
                │   └── ThemeToggle ◄── Pre-auth toggle
                │
                └── Protected Routes
                    ├── Navbar
                    │   └── ThemeToggle ◄── Main toggle
                    │
                    ├── Index (Dashboard)
                    ├── Project
                    └── Other Pages
```

---

## File Structure

```
frontend/
├── src/
│   ├── contexts/
│   │   ├── AuthContext.tsx
│   │   └── ThemeContext.tsx ◄── NEW: Theme management
│   │
│   ├── components/
│   │   ├── ThemeToggle.tsx ◄── NEW: Toggle UI
│   │   │
│   │   ├── layout/
│   │   │   └── Navbar.tsx (modified)
│   │   │
│   │   └── ui/
│   │       └── [all shadcn components]
│   │
│   ├── pages/
│   │   ├── Login.tsx (modified)
│   │   ├── Index.tsx
│   │   └── Project.tsx
│   │
│   ├── App.tsx (modified)
│   └── index.css (modified)
│
└── tailwind.config.ts
```

---

## State Management Flow

```
┌─────────────────────────────────────────────────────────────┐
│                     ThemeContext.tsx                         │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. Initialize State                                         │
│     ↓                                                        │
│  2. Check localStorage                                       │
│     ├─ Found? Use stored value                              │
│     └─ Not found? Default to "system"                       │
│     ↓                                                        │
│  3. Apply Theme                                              │
│     ├─ If "system": Check OS preference                     │
│     ├─ If "light": Apply light mode                         │
│     └─ If "dark": Apply dark mode                           │
│     ↓                                                        │
│  4. Update DOM                                               │
│     ├─ Remove existing classes                              │
│     └─ Add new class (.dark or none)                        │
│     ↓                                                        │
│  5. Save to localStorage                                     │
│     └─ Store user preference                                │
│     ↓                                                        │
│  6. Listen for Changes                                       │
│     ├─ System theme changes (mediaQuery)                    │
│     ├─ User toggles theme (setTheme)                        │
│     └─ Page navigation (persist)                            │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## CSS Variable Resolution

```
HTML Element
    │
    │ className includes "dark"?
    │
    ├─ YES → Use .dark variables
    │         └─ --background: 222 47% 6%
    │         └─ --foreground: 210 40% 98%
    │         └─ --primary: 187 85% 53%
    │
    └─ NO → Use :root variables  
              └─ --background: 0 0% 100%
              └─ --foreground: 222 47% 11%
              └─ --primary: 187 85% 45%

Component renders with:
  className="bg-background text-foreground"
        ↓                    ↓
  Tailwind converts to:
  background-color: hsl(var(--background))
  color: hsl(var(--foreground))
        ↓
  Browser looks up CSS variable
  based on .dark class presence
        ↓
  Applies final color value
```

---

## Theme Detection Logic

```
┌──────────────────────────────────────────────────┐
│         User's Theme Preference                   │
└──────────────────┬───────────────────────────────┘
                   │
        ┌──────────┴──────────┐
        │                     │
    "system"?            "light/dark"?
        │                     │
        YES                   NO
        │                     │
        ▼                     ▼
┌───────────────┐      ┌──────────────┐
│ Check OS      │      │ Use Selected │
│ Preference    │      │    Theme     │
│               │      │              │
│ matchMedia(   │      │ Apply Direct │
│  'prefers-    │      │              │
│   color-      │      └──────────────┘
│   scheme:     │
│   dark'       │
│ )             │
└───────┬───────┘
        │
        ├─ matches = true → Dark Mode
        │
        └─ matches = false → Light Mode
```

---

## Transition Flow

```
User Clicks Theme Toggle
        │
        ▼
    Change State
        │
        ▼
    Update DOM Class
    (add/remove .dark)
        │
        ▼
    CSS Transitions Trigger
    (200ms duration)
        │
        ├─ background-color transitions
        ├─ color transitions
        ├─ border-color transitions
        └─ fill/stroke transitions
        │
        ▼
    Visual Update Complete
    (smooth, no jarring)
```

---

## Storage Schema

```javascript
// localStorage
{
  "theme": "light" | "dark" | "system"  // User's selection
}

// No need to store actualTheme - computed on load
```

---

## Hook Usage Pattern

```typescript
// In any component:

import { useTheme } from "@/contexts/ThemeContext";

function MyComponent() {
  const { theme, setTheme, actualTheme } = useTheme();
  
  // theme: User's selection ("light" | "dark" | "system")
  // actualTheme: Resolved theme ("light" | "dark")
  // setTheme: Function to change theme
  
  return (
    <div>
      <button onClick={() => setTheme("light")}>
        Switch to Light
      </button>
      <div>Current: {actualTheme}</div>
    </div>
  );
}
```

---

## Event Listeners

```
ThemeProvider Sets Up:

1. useEffect #1 - Theme Application
   ├─ Runs when 'theme' state changes
   ├─ Updates DOM classes
   ├─ Saves to localStorage
   └─ Sets actualTheme

2. useEffect #2 - System Preference Listener
   ├─ Only active when theme === "system"
   ├─ Listens to: matchMedia('prefers-color-scheme: dark')
   ├─ On change: Updates DOM immediately
   └─ Cleanup: Removes listener on unmount
```

---

## Performance Considerations

```
Optimization Strategy:

1. CSS-Only Transitions
   ├─ GPU accelerated
   ├─ No JavaScript calculations
   └─ Smooth 60fps

2. Minimal Re-renders
   ├─ Context updates only on theme change
   ├─ Components don't need to re-render
   └─ CSS handles visual updates

3. Lazy Loading
   ├─ Theme loaded once on mount
   ├─ Cached in localStorage
   └─ No network requests

4. Bundle Size
   ├─ ThemeContext: ~2KB
   ├─ ThemeToggle: ~1KB
   └─ Total: ~3KB minified
```

---

## Browser Support Matrix

```
Feature                  Chrome  Firefox  Safari  Edge
─────────────────────────────────────────────────────
CSS Custom Properties      ✅      ✅       ✅     ✅
prefers-color-scheme       ✅      ✅       ✅     ✅
localStorage               ✅      ✅       ✅     ✅
matchMedia                 ✅      ✅       ✅     ✅
CSS Transitions            ✅      ✅       ✅     ✅
─────────────────────────────────────────────────────
Overall Support            ✅      ✅       ✅     ✅
```

---

## Accessibility Flow

```
User Interaction Methods:

1. Mouse/Touch
   ├─ Click theme toggle button
   ├─ Select option from dropdown
   └─ Visual feedback (icons, checkmarks)

2. Keyboard
   ├─ Tab to theme toggle
   ├─ Enter/Space to open menu
   ├─ Arrow keys to navigate options
   ├─ Enter to select
   └─ Focus indicators visible

3. Screen Reader
   ├─ Button labeled "Toggle theme"
   ├─ Menu options announced
   ├─ Current selection indicated
   └─ Changes announced

All paths lead to:
   └─ setTheme() called
       └─ Theme updates for everyone
```

---

## Error Handling

```
Potential Issues & Handling:

1. localStorage Disabled
   ├─ Try/catch around localStorage calls
   ├─ Fall back to state-only mode
   └─ Theme works, just not persistent

2. matchMedia Not Supported
   ├─ Check if window.matchMedia exists
   ├─ Fall back to manual light/dark only
   └─ System option hidden

3. CSS Variables Not Supported
   ├─ Fallback colors in Tailwind
   └─ Graceful degradation

4. Invalid Stored Value
   ├─ Validate on load
   ├─ Default to "system" if invalid
   └─ Save corrected value
```

---

## Testing Strategy

```
Test Pyramid:

Unit Tests (If Implemented)
├─ ThemeContext state management
├─ Theme resolution logic
└─ localStorage interactions

Integration Tests (If Implemented)
├─ ThemeProvider + ThemeToggle
├─ Theme persistence
└─ System preference detection

Manual Tests (Documented in THEME_TESTING_GUIDE.md)
├─ Visual verification
├─ User interaction flows
├─ Cross-browser testing
└─ Accessibility testing
```

---

## Architecture Benefits

✅ **Separation of Concerns**
   - Context manages state
   - CSS handles visuals
   - Components stay simple

✅ **Single Source of Truth**
   - Theme state in one place
   - All components read from context
   - No prop drilling

✅ **Performance**
   - Minimal re-renders
   - CSS transitions (GPU)
   - Lightweight bundle

✅ **Maintainability**
   - Clear file structure
   - Well-documented
   - Easy to extend

✅ **User Experience**
   - Smooth transitions
   - Persistent preferences
   - System awareness

---

## Extension Points

Want to add more themes?

```typescript
// In ThemeContext.tsx
type Theme = "light" | "dark" | "system" | "high-contrast";

// In index.css
.high-contrast {
  --background: 0 0% 0%;
  --foreground: 0 0% 100%;
  // ... more high-contrast colors
}

// In ThemeToggle.tsx
<DropdownMenuItem onClick={() => setTheme("high-contrast")}>
  <Contrast className="h-4 w-4" />
  High Contrast
</DropdownMenuItem>
```

---

**Architecture designed for:**
- ✅ Scalability
- ✅ Maintainability  
- ✅ Performance
- ✅ User Experience
- ✅ Developer Experience

**Ready for production!** 🚀

