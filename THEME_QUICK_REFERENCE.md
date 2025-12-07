# Quick Theme Reference

## 🎯 Quick Start

### Using Theme in Your Component

```typescript
import { useTheme } from "@/contexts/ThemeContext";

function MyComponent() {
  const { theme, setTheme, actualTheme } = useTheme();
  
  return (
    <div className="bg-background text-foreground">
      {/* Your component */}
    </div>
  );
}
```

## 🎨 Common Tailwind Classes (Theme-Aware)

### Backgrounds
```tsx
className="bg-background"        // Main background
className="bg-card"              // Card/panel background
className="bg-primary"           // Primary brand color
className="bg-secondary"         // Secondary surface
className="bg-muted"             // Muted background
```

### Text Colors
```tsx
className="text-foreground"      // Primary text
className="text-muted-foreground" // Muted text
className="text-primary"         // Primary brand text
className="text-destructive"     // Error text
className="text-success"         // Success text
```

### Borders
```tsx
className="border-border"        // Standard border
className="border-primary"       // Primary colored border
className="border-muted"         // Muted border
```

## 🎨 Color Palette Quick Reference

### Light Mode
- Background: White `#FFFFFF`
- Text: Dark Blue `#0F1419`
- Primary: Cyan `#1FB6C7`
- Border: Light Gray `#E5E7EB`

### Dark Mode
- Background: Very Dark Blue `#0D1117`
- Text: Off-White `#F0F6FC`
- Primary: Bright Cyan `#30D5E8`
- Border: Dark Gray `#21262D`

## 💡 Best Practices

### ✅ DO
```tsx
// Use semantic color names
<div className="bg-background text-foreground">

// Use theme hook when needed
const { actualTheme } = useTheme();

// Let CSS variables handle colors
style={{ background: 'hsl(var(--primary))' }}
```

### ❌ DON'T
```tsx
// Don't hardcode colors
<div className="bg-white text-black">

// Don't use hex colors directly
style={{ background: '#FFFFFF' }}

// Don't check theme for colors
{theme === 'dark' ? '#000' : '#FFF'}
```

## 🔧 Advanced Usage

### Custom CSS with Theme
```css
.my-element {
  background: hsl(var(--background));
  color: hsl(var(--foreground));
  border: 1px solid hsl(var(--border));
}

/* With opacity */
.my-element-transparent {
  background: hsl(var(--background) / 0.5);
}
```

### Conditional Styling Based on Theme
```typescript
const { actualTheme } = useTheme();

// Only if truly necessary (rare)
const logoSrc = actualTheme === 'dark' 
  ? '/logo-dark.svg' 
  : '/logo-light.svg';
```

## 📱 Theme Toggle Locations

1. **Navbar** (authenticated pages)
   - `frontend/src/components/layout/Navbar.tsx`

2. **Login Page** (pre-auth)
   - `frontend/src/pages/Login.tsx`

## 🎨 Available Color Tokens

| Token | Purpose | Light Mode | Dark Mode |
|-------|---------|------------|-----------|
| `background` | Main background | White | Very dark blue |
| `foreground` | Primary text | Dark | Light |
| `card` | Card backgrounds | White | Dark blue |
| `primary` | Brand color | Cyan | Bright cyan |
| `secondary` | Alt surfaces | Light gray | Dark gray |
| `muted` | Muted elements | Gray | Gray |
| `accent` | Accent elements | Purple | Purple |
| `destructive` | Errors | Red | Red |
| `success` | Success states | Green | Green |
| `warning` | Warnings | Amber | Amber |
| `border` | Borders | Light gray | Dark gray |

## 🚀 Testing Your Component

```bash
# Run dev server
npm run dev

# Toggle between themes and verify:
# 1. Text is readable
# 2. Borders are visible
# 3. Interactive elements work
# 4. No color flashing
```

## 📚 Full Documentation

See `THEME_IMPLEMENTATION.md` for complete details.

