# Light Mode Theme Implementation Guide

## Overview

This application now supports a complete theme system with **Light Mode**, **Dark Mode**, and **System Preference** detection. The implementation follows modern UX best practices with smooth transitions and persistent user preferences.

---

## 🎨 Color Palette Design

### Light Mode Colors

The light mode palette is designed with:
- **High contrast ratios** (WCAG AA compliant)
- **Clean, professional appearance**
- **Brand identity preservation** (maintained cyan primary color)

#### Core Colors
- **Background**: Pure white (`hsl(0 0% 100%)`)
- **Foreground**: Deep dark blue (`hsl(222 47% 11%)`)
- **Primary**: Cyan blue (`hsl(187 85% 45%)`)
- **Secondary**: Light gray (`hsl(220 13% 95%)`)
- **Muted**: Neutral gray (`hsl(220 9% 46%)`)

#### Status Colors
- **Success**: Green (`hsl(160 84% 39%)`)
- **Warning**: Amber (`hsl(38 92% 50%)`)
- **Destructive**: Red (`hsl(0 84% 60%)`)
- **Accent**: Purple (`hsl(262 83% 58%)`)

### Dark Mode Colors (Existing)

Maintained the existing dark mode palette with rich, deep tones:
- **Background**: Very dark blue (`hsl(222 47% 6%)`)
- **Foreground**: Off-white (`hsl(210 40% 98%)`)
- **Primary**: Bright cyan (`hsl(187 85% 53%)`)

---

## 🔧 Implementation Details

### 1. Theme Context (`ThemeContext.tsx`)

Manages theme state with:
- **Three modes**: `light`, `dark`, `system`
- **localStorage persistence**: Saves user preference
- **System detection**: Respects OS-level preferences
- **Real-time updates**: Listens to system theme changes

```typescript
const { theme, setTheme, actualTheme } = useTheme();
```

### 2. Theme Toggle Component (`ThemeToggle.tsx`)

A dropdown menu allowing users to:
- Switch to Light mode
- Switch to Dark mode
- Use System preference
- Visual indicator of current selection

### 3. CSS Variables (Tailwind + CSS Custom Properties)

All colors are defined as CSS custom properties in `index.css`:

```css
:root {
  /* Light mode variables */
  --background: 0 0% 100%;
  /* ... */
}

.dark {
  /* Dark mode variables */
  --background: 222 47% 6%;
  /* ... */
}
```

### 4. Smooth Transitions

All theme-related properties transition smoothly:

```css
* {
  transition-property: background-color, border-color, color, fill, stroke;
  transition-timing-function: cubic-bezier(0.4, 0, 0.2, 1);
  transition-duration: 200ms;
}
```

---

## 📍 Theme Toggle Placement

### Authenticated Pages (with Navbar)
- Located in the top-right navbar
- Next to notification bell icon
- Accessible on all authenticated pages

### Login Page
- Fixed position in top-right corner
- Available before authentication
- Allows theme preference before login

---

## 💾 Persistence & System Detection

### localStorage
User preferences are saved to `localStorage` with key `"theme"`:

```typescript
localStorage.setItem("theme", theme); // "light" | "dark" | "system"
```

### System Preference Detection
When set to "system", the app:
1. Checks `prefers-color-scheme` media query
2. Applies corresponding theme
3. Listens for OS-level theme changes
4. Updates automatically when system theme changes

---

## 🎯 Accessibility Features

### WCAG Compliance
- ✅ **Contrast Ratios**: All text meets WCAG AA standards
  - Light mode: Dark text on white background (contrast ratio > 7:1)
  - Dark mode: Light text on dark background (contrast ratio > 7:1)

### Focus Indicators
- Clear focus rings on interactive elements
- Maintained in both themes
- Uses primary color for visibility

### Screen Reader Support
- Theme toggle has `sr-only` label
- All interactive elements properly labeled

---

## 🚀 Usage

### For Users

**Change Theme:**
1. Click the sun/moon icon in the navbar
2. Select your preferred theme:
   - **Light**: White background, dark text
   - **Dark**: Dark background, light text  
   - **System**: Follows your device settings

**Your preference is automatically saved and will be remembered on your next visit.**

### For Developers

**Using Theme in Components:**

```typescript
import { useTheme } from "@/contexts/ThemeContext";

function MyComponent() {
  const { theme, setTheme, actualTheme } = useTheme();
  
  // theme: "light" | "dark" | "system"
  // actualTheme: "light" | "dark" (resolved theme)
  
  return (
    <div>
      Current theme: {actualTheme}
    </div>
  );
}
```

**Styling for Both Themes:**

Use Tailwind's semantic color classes:

```tsx
// These automatically adapt to the current theme
<div className="bg-background text-foreground">
  <div className="bg-card text-card-foreground">
    Card content
  </div>
</div>
```

**Custom Styles:**

```css
.my-component {
  /* Uses CSS variables */
  background: hsl(var(--background));
  color: hsl(var(--foreground));
  border: 1px solid hsl(var(--border));
}
```

---

## 📦 Files Modified/Created

### Created
- `frontend/src/contexts/ThemeContext.tsx` - Theme management context
- `frontend/src/components/ThemeToggle.tsx` - Theme switcher UI
- `THEME_IMPLEMENTATION.md` - This documentation

### Modified
- `frontend/src/index.css` - Added light mode color palette
- `frontend/src/App.tsx` - Added ThemeProvider
- `frontend/src/components/layout/Navbar.tsx` - Added ThemeToggle
- `frontend/src/pages/Login.tsx` - Added ThemeToggle
- `frontend/tailwind.config.ts` - Already configured for dark mode

---

## 🎨 Design Decisions

### Why HSL Color Space?
- **Easier to maintain**: Adjust lightness/saturation independently
- **Better gradients**: Smoother color transitions
- **Accessibility**: Easier to calculate contrast ratios

### Why CSS Custom Properties?
- **Runtime switching**: No rebuild needed to change themes
- **Cascade support**: Inherit theme values naturally
- **Browser compatibility**: Excellent modern browser support

### Why Three Options (Light/Dark/System)?
- **User control**: Some prefer to override system settings
- **Context awareness**: Auto-adapt to environment
- **Flexibility**: Best UX for all scenarios

---

## 🔮 Future Enhancements

### Potential Additions
1. **Custom Color Schemes**: Allow users to customize colors
2. **High Contrast Mode**: Extra-high contrast for accessibility
3. **Scheduled Themes**: Auto-switch based on time of day
4. **Per-Project Themes**: Different themes for different projects
5. **Theme Presets**: Additional pre-defined color schemes

---

## 🐛 Troubleshooting

### Theme Not Persisting?
- Check browser localStorage is enabled
- Clear cache and reload

### Colors Look Wrong?
- Ensure latest CSS is loaded
- Check browser DevTools for CSS variable values

### Transition Looks Janky?
- Reduce motion in accessibility settings may affect transitions
- Some browsers may render transitions differently

---

## 📝 Testing Checklist

- [x] Toggle works on Login page
- [x] Toggle works on authenticated pages
- [x] Light mode colors have good contrast
- [x] Dark mode still works correctly
- [x] System preference detection works
- [x] Theme persists after reload
- [x] All components render correctly in both themes
- [x] Smooth transitions between themes
- [x] No flashing on page load

---

## 📚 References

- [WCAG 2.1 Contrast Guidelines](https://www.w3.org/WAI/WCAG21/Understanding/contrast-minimum.html)
- [Tailwind CSS Dark Mode](https://tailwindcss.com/docs/dark-mode)
- [CSS Custom Properties](https://developer.mozilla.org/en-US/docs/Web/CSS/Using_CSS_custom_properties)
- [prefers-color-scheme](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-color-scheme)

---

**Version**: 1.0  
**Last Updated**: December 2025  
**Maintained By**: RAG System Development Team

