# 🧪 Theme Testing Guide

## Quick Visual Test

Follow these steps to verify the theme implementation:

---

## 🚀 Step 1: Start the Application

```bash
# Terminal 1 - Backend (if not running)
cd backend
poetry run python main.py

# Terminal 2 - Frontend (if not running)
cd frontend
npm run dev
```

Open browser: `http://localhost:5173` (or the port shown in terminal)

---

## 🧪 Step 2: Test Login Page (Pre-Authentication)

### What to Check:

1. **Theme Toggle Visible**
   - Look for sun ☀️ or moon 🌙 icon in top-right corner
   - Click to open dropdown menu

2. **Switch to Light Mode**
   - Click "Light" option
   - Page should transition smoothly to white background
   - Check ✓ appears next to "Light"

3. **Visual Checks (Light Mode)**
   - [ ] Background is white
   - [ ] Text is dark and readable
   - [ ] Logo/brand colors visible
   - [ ] Card has subtle shadow
   - [ ] Input borders visible
   - [ ] Primary buttons are cyan
   - [ ] No jarring color transitions

4. **Switch to Dark Mode**
   - Click theme toggle again
   - Select "Dark"
   - Should transition smoothly to dark theme

5. **Visual Checks (Dark Mode)**
   - [ ] Background is dark blue
   - [ ] Text is light/white
   - [ ] Card has glow effect
   - [ ] Input borders visible
   - [ ] Primary buttons are bright cyan
   - [ ] Smooth transition occurred

6. **Test System Preference**
   - Select "System" option
   - Should match your OS theme
   - Change OS theme (Mac: System Preferences)
   - App should update automatically

---

## 🔐 Step 3: Test After Login

### Login Process:
1. Create account or login
2. Navigate to dashboard

### Dashboard Tests:

1. **Theme Toggle in Navbar**
   - Located next to notification bell
   - Click to open theme menu
   - All three options available

2. **Light Mode Dashboard**
   - [ ] White background
   - [ ] Project cards have subtle borders
   - [ ] Text is readable
   - [ ] Hover effects work
   - [ ] Search bar styled correctly
   - [ ] Buttons visible

3. **Dark Mode Dashboard**
   - [ ] Dark blue background
   - [ ] Project cards have glow
   - [ ] Text is bright and clear
   - [ ] Hover effects work
   - [ ] Search bar styled correctly
   - [ ] Buttons have glow effect

---

## 📁 Step 4: Test Project Page

### Navigate to any project

1. **Sidebar**
   - [ ] Light mode: Light gray background
   - [ ] Dark mode: Dark background
   - [ ] Icons visible in both
   - [ ] Active item highlighted

2. **Chat Interface**
   - [ ] Messages readable
   - [ ] Input box styled
   - [ ] Send button visible
   - [ ] Timestamps readable

3. **Data Sources Panel**
   - [ ] Cards styled correctly
   - [ ] Badges visible
   - [ ] Status indicators work
   - [ ] Buttons accessible

---

## 🎨 Step 5: Test Interactive Elements

### Modals & Dialogs

1. **Create Project Modal**
   - Click "+" button on dashboard
   - [ ] Modal backdrop visible
   - [ ] Modal content styled
   - [ ] Form inputs work
   - [ ] Buttons styled

2. **Add Source Modal**
   - In project, click "Add Source"
   - [ ] Tabs visible
   - [ ] Form fields styled
   - [ ] Dropdowns work
   - [ ] Submit button styled

### Dropdowns & Menus

1. **User Menu (Avatar)**
   - Click avatar in navbar
   - [ ] Menu dropdown styled
   - [ ] Text readable
   - [ ] Hover effects work
   - [ ] Separators visible

2. **Theme Toggle Menu**
   - [ ] Sun/moon icon changes
   - [ ] Menu positioned correctly
   - [ ] Options clearly labeled
   - [ ] Check mark visible

---

## ⚡ Step 6: Test Transitions

1. **Smooth Switching**
   - Switch between Light/Dark rapidly
   - [ ] Transitions smooth (200ms)
   - [ ] No flashing
   - [ ] No layout shift
   - [ ] No color jumps

2. **Page Navigation**
   - Switch theme
   - Navigate between pages
   - [ ] Theme persists
   - [ ] No delay loading theme
   - [ ] Consistent colors

---

## 💾 Step 7: Test Persistence

1. **Refresh Test**
   - Set theme to Light
   - Refresh page (Cmd+R / Ctrl+R)
   - [ ] Light theme persists

2. **Close & Reopen**
   - Set theme to Dark
   - Close browser tab
   - Open app again
   - [ ] Dark theme persists

3. **System Preference**
   - Set to "System"
   - Refresh page
   - [ ] Matches OS theme
   - [ ] "System" still selected

---

## 🎯 Step 8: Accessibility Tests

### Keyboard Navigation

1. **Tab Through Elements**
   - Press Tab repeatedly
   - [ ] Focus indicators visible
   - [ ] Theme toggle focusable
   - [ ] Focus ring visible in both themes

2. **Theme Toggle via Keyboard**
   - Tab to theme toggle
   - Press Enter/Space to open
   - Use arrow keys to navigate
   - Press Enter to select
   - [ ] Works without mouse

### Contrast Check

1. **Light Mode**
   - [ ] All text readable
   - [ ] No low-contrast text
   - [ ] Buttons clearly visible
   - [ ] Links distinguishable

2. **Dark Mode**
   - [ ] All text readable
   - [ ] No glare or eye strain
   - [ ] Buttons clearly visible
   - [ ] Links distinguishable

---

## 🖥️ Step 9: Browser Compatibility

### Test in Different Browsers (if available)

1. **Chrome**
   - [ ] Themes work
   - [ ] Transitions smooth
   - [ ] No console errors

2. **Firefox**
   - [ ] Themes work
   - [ ] Transitions smooth
   - [ ] No console errors

3. **Safari**
   - [ ] Themes work
   - [ ] Transitions smooth
   - [ ] No console errors

---

## 📱 Step 10: Responsive Testing

### Desktop (1920x1080)
   - [ ] Theme toggle visible
   - [ ] All elements styled
   - [ ] No overflow issues

### Tablet (768px)
   - [ ] Theme toggle visible
   - [ ] Layout adapts
   - [ ] Touch targets adequate

### Mobile (375px)
   - [ ] Theme toggle accessible
   - [ ] Text readable
   - [ ] Buttons usable

---

## ✅ Success Criteria

All of the following should be true:

- [ ] Theme toggle appears in navbar (authenticated)
- [ ] Theme toggle appears on login page (pre-auth)
- [ ] Three options available: Light, Dark, System
- [ ] Light mode has white background, dark text
- [ ] Dark mode has dark background, light text
- [ ] System preference auto-detects OS theme
- [ ] Theme persists after page refresh
- [ ] Theme persists after browser restart
- [ ] Smooth 200ms transitions between themes
- [ ] No color flashing or jarring changes
- [ ] All components visible in both themes
- [ ] Text readable in both themes (WCAG AA)
- [ ] Interactive elements work in both
- [ ] Keyboard navigation works
- [ ] No console errors
- [ ] No linter errors

---

## 🐛 Common Issues & Solutions

### Issue: Theme Doesn't Persist
**Solution:** Check browser localStorage is enabled

```javascript
// In browser console:
localStorage.getItem('theme') // Should return "light", "dark", or "system"
```

### Issue: Colors Look Wrong
**Solution:** Hard refresh to clear cache

```
Mac: Cmd + Shift + R
Windows: Ctrl + Shift + R
```

### Issue: Toggle Not Visible
**Solution:** Check ThemeProvider is wrapping app

```typescript
// In App.tsx
<ThemeProvider>
  {/* ... rest of app */}
</ThemeProvider>
```

### Issue: System Theme Not Detecting
**Solution:** Check browser supports prefers-color-scheme

```javascript
// In browser console:
window.matchMedia('(prefers-color-scheme: dark)').matches
```

---

## 📸 Visual Checklist

### Light Mode Should Show:
- ☀️ Sun icon in theme toggle
- ⬜ White/light backgrounds
- ⬛ Dark text
- 🔵 Cyan primary color
- 📄 Subtle shadows
- 🎨 Clean, professional look

### Dark Mode Should Show:
- 🌙 Moon icon in theme toggle
- ⬛ Dark blue backgrounds
- ⬜ Light/white text
- 💙 Bright cyan primary
- ✨ Glow effects
- 🌃 Modern, sleek look

---

## 🎉 If All Tests Pass

**Congratulations!** The theme implementation is working correctly!

You now have:
- ✅ Fully functional light/dark mode
- ✅ System preference support
- ✅ Persistent user preferences
- ✅ Smooth transitions
- ✅ Accessible design
- ✅ Professional appearance

---

## 📊 Test Report Template

```markdown
# Theme Test Report

**Date:** [Date]
**Tester:** [Name]
**Browser:** [Chrome/Firefox/Safari]
**OS:** [Mac/Windows/Linux]

## Results

- [ ] Login page theme toggle: PASS / FAIL
- [ ] Navbar theme toggle: PASS / FAIL
- [ ] Light mode colors: PASS / FAIL
- [ ] Dark mode colors: PASS / FAIL
- [ ] System preference: PASS / FAIL
- [ ] Persistence: PASS / FAIL
- [ ] Transitions: PASS / FAIL
- [ ] All components: PASS / FAIL
- [ ] Accessibility: PASS / FAIL
- [ ] No errors: PASS / FAIL

## Notes
[Any issues or observations]

## Overall: PASS / FAIL
```

---

**Happy Testing!** 🎨✨

