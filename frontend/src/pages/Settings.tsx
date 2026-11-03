import { useEffect, useState, type FormEvent } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { useQueryClient } from "@tanstack/react-query";

import { Button } from "@/components/ui/Button";
import { Icon, type IconName } from "@/components/icons";
import { Avatar } from "@/components/social/PostCallModal";
import {
  RowValue,
  SettingsRow,
  SettingsSection,
  Switch,
} from "@/components/settings/primitives";
import {
  ClearCacheModal,
  DeleteAccountModal,
  HelpCenterModal,
  LegalModal,
} from "@/components/settings/SettingsModals";
import { PRIVACY_POLICY, TERMS_OF_SERVICE, type LegalDoc } from "@/components/settings/content";
import { APP_BUILD, APP_VERSION, SUPPORT_TELEGRAM_URL } from "@/lib/constants";
import { clearAllLocalData, clearLocalCache, formatBytes } from "@/lib/localCache";
import { telegram } from "@/lib/telegram";
import type { Theme } from "@/lib/theme";
import { deleteMe, updateMe } from "@/services/userService";
import { useOnboardingStore } from "@/store/onboardingStore";
import { useThemeStore } from "@/store/themeStore";
import { useToastStore } from "@/store/toastStore";
import { useUserStore } from "@/store/userStore";
import type { NotificationPrefKey, User } from "@/types";

const NAME_MIN = 2;
const NAME_MAX = 64;

/** Control, zero-width and bidi-override characters (spoofing / hidden text). */
const FORBIDDEN_CHARS = new RegExp(
  // eslint-disable-next-line no-control-regex -- stripping control chars is the point
  "[\\u0000-\\u001f\\u007f\\u200b-\\u200f\\u202a-\\u202e\\u2060-\\u2064\\ufeff]",
  "g",
);

/** Mirror of the backend's full_name normalisation (schemas/user.py). */
function normalizeName(raw: string): string {
  return raw
    .replace(FORBIDDEN_CHARS, "")
    .replace(/\s+/g, " ")
    .trim();
}

function errorMessage(err: unknown): string {
  return err instanceof Error && err.message ? err.message : "Please try again.";
}

export default function Settings() {
  const user = useUserStore((s) => s.user);

  if (!user) {
    return (
      <div className="flex flex-col items-center gap-3 py-16 text-center">
        <span className="h-6 w-6 animate-spin rounded-full border-2 border-accent/30 border-t-accent" />
        <p className="text-sm text-content-muted">Loading your settings…</p>
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-4">
      <ProfileHero user={user} />
      <AccountSection user={user} index={0} />
      <NotificationsSection user={user} index={1} />
      <AppearanceSection index={2} />
      <PrivacySection user={user} index={3} />
      <SupportSection index={4} />

      <motion.footer
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.5 }}
        className="flex flex-col items-center gap-1 pt-2 text-center"
      >
        <span className="bg-gradient-to-r from-accent to-gold bg-clip-text text-sm font-bold text-transparent">
          UniPrism
        </span>
        <span className="font-mono text-2xs text-content-faint">
          v{APP_VERSION} · build {APP_BUILD}
        </span>
      </motion.footer>
    </div>
  );
}

/* ================================================================== */
/* Hero                                                                */
/* ================================================================== */

// Fixed brand gradient (warm dark → terracotta), same as Referral hero.
const HERO_GRADIENT = "linear-gradient(140deg, #1A1A1A 0%, #2A1C16 55%, #6B2F1C 100%)";

function ProfileHero({ user }: { user: User }) {
  const name = user.full_name || user.username || "Student";
  const since = new Date(user.created_at).toLocaleDateString("en-US", {
    month: "short",
    year: "numeric",
  });

  return (
    <motion.div
      initial={{ opacity: 0, y: 10, scale: 0.98 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
      className="relative overflow-hidden rounded-3xl p-5 text-white shadow-xl"
      style={{ background: HERO_GRADIENT }}
    >
      {/* decorative glow */}
      <div
        aria-hidden
        className="pointer-events-none absolute -right-10 -top-12 h-40 w-40 rounded-full opacity-40 blur-2xl"
        style={{ background: "radial-gradient(circle, #E8A33D 0%, transparent 70%)" }}
      />
      <div className="relative flex items-center gap-4">
        <div className="rounded-full p-0.5" style={{ background: "linear-gradient(135deg,#E8A33D,#C65D3B)" }}>
          <Avatar name={name} photoUrl={user.photo_url} size="lg" />
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate text-lg font-bold leading-tight">{name}</p>
          {user.username && (
            <p className="truncate text-sm text-white/60">@{user.username}</p>
          )}
          <div className="mt-2 flex flex-wrap items-center gap-1.5">
            <span className="inline-flex items-center gap-1 rounded-full bg-white/10 px-2 py-0.5 text-2xs font-semibold text-[#F5C77E]">
              <Icon name="coin" size={11} strokeWidth={2} />
              {user.coin_balance.toLocaleString("en-US")} coins
            </span>
            <span className="inline-flex items-center gap-1 rounded-full bg-white/10 px-2 py-0.5 text-2xs font-medium text-white/70">
              <Icon name="calendar" size={11} strokeWidth={2} />
              Since {since}
            </span>
          </div>
        </div>
      </div>
    </motion.div>
  );
}

/* ================================================================== */
/* 1. Account                                                          */
/* ================================================================== */

function AccountSection({ user, index }: { user: User; index: number }) {
  const setUser = useUserStore((s) => s.setUser);
  const showToast = useToastStore((s) => s.show);

  const current = user.full_name ?? "";
  const [name, setName] = useState(current);
  const [saving, setSaving] = useState(false);
  const [justSaved, setJustSaved] = useState(false);

  // Pick up external changes (e.g. login re-sync) while the field is untouched.
  useEffect(() => setName(current), [current]);

  const normalized = normalizeName(name);
  const dirty = normalized !== normalizeName(current);
  const error =
    normalized.length < NAME_MIN
      ? `Name must be at least ${NAME_MIN} characters.`
      : normalized.length > NAME_MAX
        ? `Name must be at most ${NAME_MAX} characters.`
        : null;
  const showError = dirty && error !== null;

  const save = async (e?: FormEvent) => {
    e?.preventDefault();
    if (!dirty || error || saving) return;
    setSaving(true);
    try {
      const updated = await updateMe({ full_name: normalized });
      setUser({ ...user, ...updated });
      setName(updated.full_name ?? normalized);
      telegram.hapticNotify("success");
      showToast({ type: "success", title: "Profile updated", message: "Your new name is saved." });
      setJustSaved(true);
      setTimeout(() => setJustSaved(false), 1800);
    } catch (err) {
      telegram.hapticNotify("error");
      showToast({ type: "error", title: "Couldn't save changes", message: errorMessage(err) });
    } finally {
      setSaving(false);
    }
  };

  return (
    <SettingsSection icon="user" title="Account" index={index}>
      <form onSubmit={save} className="space-y-4 p-4">
        {/* Full name */}
        <div>
          <div className="flex items-baseline justify-between">
            <label htmlFor="settings-full-name" className="text-xs font-semibold text-content-primary">
              Full name
            </label>
            <span
              className={`font-mono text-2xs ${
                normalized.length > NAME_MAX ? "text-danger" : "text-content-faint"
              }`}
            >
              {normalized.length}/{NAME_MAX}
            </span>
          </div>
          <div className="relative mt-1.5">
            <span className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-content-faint">
              <Icon name="user" size={16} strokeWidth={1.75} />
            </span>
            <input
              id="settings-full-name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              maxLength={NAME_MAX + 16}
              autoComplete="name"
              placeholder="Your full name"
              aria-invalid={showError}
              aria-describedby="settings-full-name-hint"
              className={`h-12 w-full rounded-xl border bg-surface-primary pl-10 pr-3.5 text-sm text-content-primary placeholder:text-content-faint transition-colors focus:outline-none focus:ring-2 ${
                showError
                  ? "border-danger focus:ring-danger/20"
                  : "border-border focus:border-accent focus:ring-accent/20"
              }`}
            />
          </div>
          <p
            id="settings-full-name-hint"
            className={`mt-1.5 text-2xs ${showError ? "text-danger" : "text-content-muted"}`}
          >
            {showError ? error : "Shown to friends and on your public profile."}
          </p>
        </div>

        {/* Telegram username (read-only) */}
        <div>
          <span className="text-xs font-semibold text-content-primary">Telegram username</span>
          <div className="mt-1.5 flex h-12 items-center gap-2.5 rounded-xl border border-dashed border-border bg-surface-subtle px-3.5">
            <Icon name="at-sign" size={16} strokeWidth={1.75} className="shrink-0 text-content-faint" />
            <span className="min-w-0 flex-1 truncate text-sm text-content-muted">
              {user.username ?? "Not set"}
            </span>
            <span className="inline-flex shrink-0 items-center gap-1 rounded-md bg-surface-elevated px-1.5 py-0.5 text-2xs font-semibold text-content-faint">
              <Icon name="lock" size={10} strokeWidth={2.25} />
              Synced
            </span>
          </div>
          <p className="mt-1.5 text-2xs text-content-muted">
            Matches your Telegram @handle. Change it in Telegram and it updates the next time you
            open UniPrism.
          </p>
        </div>

        <Button
          type="submit"
          fullWidth
          isLoading={saving}
          disabled={!dirty || !!error}
          leftIcon={
            <AnimatePresence mode="wait" initial={false}>
              <motion.span
                key={justSaved ? "ok" : "save"}
                initial={{ scale: 0.5, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                exit={{ scale: 0.5, opacity: 0 }}
                className="flex"
              >
                <Icon name={justSaved ? "check" : "edit"} size={16} strokeWidth={2} />
              </motion.span>
            </AnimatePresence>
          }
        >
          {saving ? "Saving…" : justSaved ? "Saved" : "Save changes"}
        </Button>
      </form>
    </SettingsSection>
  );
}

/* ================================================================== */
/* 2. Notifications & Preferences                                      */
/* ================================================================== */

const NOTIFICATION_ROWS: {
  key: NotificationPrefKey;
  icon: IconName;
  label: string;
  hint: string;
  fallback: boolean;
}[] = [
  {
    key: "notify_push",
    icon: "bell",
    label: "Push notifications",
    hint: "Flash Quiz drops and streak reminders",
    fallback: true,
  },
  {
    key: "notify_deadlines",
    icon: "deadline",
    label: "Deadline reminders",
    hint: "A heads-up before saved deadlines",
    fallback: true,
  },
  {
    key: "notify_email",
    icon: "mail",
    label: "Email updates",
    hint: "Weekly digest of new scholarships",
    fallback: false,
  },
];

function NotificationsSection({ user, index }: { user: User; index: number }) {
  const setUser = useUserStore((s) => s.setUser);
  const showToast = useToastStore((s) => s.show);
  const [pending, setPending] = useState<NotificationPrefKey | null>(null);

  const toggle = async (key: NotificationPrefKey, fallback: boolean) => {
    if (pending) return;
    const base = useUserStore.getState().user ?? user;
    const previous = base[key] ?? fallback;
    const next = !previous;

    // Optimistic: flip immediately, persist to localStorage via the store.
    telegram.haptic("light");
    setUser({ ...base, [key]: next });
    setPending(key);
    try {
      const updated = await updateMe({ [key]: next });
      // Read latest store state — the user may have changed something else meanwhile.
      const latest = useUserStore.getState().user ?? user;
      setUser({ ...latest, ...updated });
    } catch (err) {
      const latest = useUserStore.getState().user ?? user;
      setUser({ ...latest, [key]: previous });
      showToast({ type: "error", title: "Couldn't update preference", message: errorMessage(err) });
    } finally {
      setPending(null);
    }
  };

  return (
    <SettingsSection icon="bell" title="Notifications & Preferences" index={index}>
      {NOTIFICATION_ROWS.map((row) => {
        const on = user[row.key] ?? row.fallback;
        return (
          <SettingsRow
            key={row.key}
            icon={row.icon}
            label={row.label}
            hint={row.hint}
            tone={on ? "accent" : "default"}
            role="switch"
            ariaChecked={on}
            disabled={pending !== null && pending !== row.key}
            onClick={() => toggle(row.key, row.fallback)}
            trailing={<Switch checked={on} busy={pending === row.key} />}
          />
        );
      })}

      {/* App language — English only */}
      <div className="flex items-center gap-3 px-4 py-3.5">
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-surface-subtle text-content-faint">
          <Icon name="globe" size={18} strokeWidth={1.75} />
        </span>
        <div className="min-w-0 flex-1">
          <label htmlFor="settings-language" className="block text-sm font-semibold text-content-primary">
            App language
          </label>
          <span className="mt-0.5 block text-xs text-content-muted">
            More languages are coming soon
          </span>
        </div>
        <div className="relative shrink-0">
          <select
            id="settings-language"
            disabled
            value="en"
            aria-disabled
            className="h-9 cursor-not-allowed appearance-none rounded-lg border border-border bg-surface-subtle pl-3 pr-8 text-xs font-medium text-content-faint opacity-80"
          >
            <option value="en">English (Default)</option>
          </select>
          <Icon
            name="chevron-down"
            size={14}
            strokeWidth={2}
            className="pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2 text-content-faint"
          />
        </div>
      </div>
    </SettingsSection>
  );
}

/* ================================================================== */
/* 3. Appearance                                                       */
/* ================================================================== */

const THEME_OPTIONS: { value: Theme; label: string; icon: IconName }[] = [
  { value: "light", label: "Light", icon: "sun" },
  { value: "dark", label: "Dark", icon: "moon" },
  { value: "system", label: "System", icon: "monitor" },
];

function ThemePreview({ variant }: { variant: Theme }) {
  // Mini UI mock: fixed colours so each preview looks right in either app theme.
  const light = { bg: "#FAF7F2", card: "#FFFFFF", line: "#E5DDD0", text: "#1A1A1A" };
  const dark = { bg: "#1A1A1A", card: "#242424", line: "#3A3A3A", text: "#F5F5F5" };

  const pane = (c: typeof light, accent: string) => (
    <div className="flex h-full flex-1 flex-col gap-1 p-1.5" style={{ background: c.bg }}>
      <div className="h-1.5 w-2/3 rounded-full" style={{ background: c.text, opacity: 0.8 }} />
      <div className="flex-1 rounded-md p-1" style={{ background: c.card, border: `1px solid ${c.line}` }}>
        <div className="h-1 w-3/4 rounded-full" style={{ background: c.line }} />
        <div className="mt-1 h-1 w-1/2 rounded-full" style={{ background: c.line }} />
      </div>
      <div className="h-2 rounded-full" style={{ background: accent }} />
    </div>
  );

  return (
    <div className="flex h-16 w-full overflow-hidden rounded-lg border border-black/5">
      {variant !== "dark" && pane(light, "#C65D3B")}
      {variant !== "light" && pane(dark, "#E07A5F")}
    </div>
  );
}

function AppearanceSection({ index }: { index: number }) {
  const theme = useThemeStore((s) => s.theme);
  const resolved = useThemeStore((s) => s.resolved);
  const setTheme = useThemeStore((s) => s.setTheme);

  const choose = (value: Theme) => {
    if (value === theme) return;
    telegram.haptic("light");
    setTheme(value);
  };

  return (
    <SettingsSection icon="sun" title="Appearance" index={index}>
      <div className="p-4">
        <div role="radiogroup" aria-label="Theme" className="grid grid-cols-3 gap-2.5">
          {THEME_OPTIONS.map((opt) => {
            const active = theme === opt.value;
            return (
              <button
                key={opt.value}
                type="button"
                role="radio"
                aria-checked={active}
                onClick={() => choose(opt.value)}
                className={`relative flex flex-col items-center gap-2 rounded-xl border p-2 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/40 ${
                  active ? "border-transparent" : "border-border hover:border-border-strong"
                }`}
              >
                {active && (
                  <motion.span
                    layoutId="theme-active"
                    className="absolute inset-0 rounded-xl border-2 border-accent bg-accent-soft/50"
                    transition={{ type: "spring", stiffness: 500, damping: 38 }}
                  />
                )}
                <span className="relative w-full">
                  <ThemePreview variant={opt.value} />
                </span>
                <span
                  className={`relative flex items-center gap-1 text-xs font-semibold ${
                    active ? "text-accent" : "text-content-muted"
                  }`}
                >
                  <Icon name={opt.icon} size={13} strokeWidth={2} />
                  {opt.label}
                </span>
              </button>
            );
          })}
        </div>
        <p className="mt-3 text-center text-2xs text-content-muted">
          {theme === "system"
            ? `Following your device · currently ${resolved}`
            : `${resolved === "dark" ? "Dark" : "Light"} mode is on`}
        </p>
      </div>
    </SettingsSection>
  );
}

/* ================================================================== */
/* 4. Privacy & Security                                               */
/* ================================================================== */

function PrivacySection({ user, index }: { user: User; index: number }) {
  const showToast = useToastStore((s) => s.show);
  const markAccountDeleted = useUserStore((s) => s.markAccountDeleted);
  const queryClient = useQueryClient();

  const [cacheOpen, setCacheOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);

  const clearCache = () => {
    const { items, bytes } = clearLocalCache();
    queryClient.clear();
    setCacheOpen(false);
    telegram.hapticNotify("success");
    showToast({
      type: "success",
      title: "Cache cleared",
      message: `Removed ${items} ${items === 1 ? "item" : "items"} (${formatBytes(bytes)}).`,
    });
  };

  const deleteAccount = async () => {
    try {
      await deleteMe();
    } catch (err) {
      telegram.hapticNotify("error");
      showToast({ type: "error", title: "Couldn't delete account", message: errorMessage(err) });
      return;
    }
    clearAllLocalData();
    queryClient.clear();
    telegram.hapticNotify("success");
    markAccountDeleted();
  };

  return (
    <>
      <SettingsSection icon="shield" title="Privacy & Security" index={index}>
        <SettingsRow
          icon="eraser"
          label="Clear cache"
          hint="Remove chat history and saved data on this device"
          onClick={() => setCacheOpen(true)}
        />
        <SettingsRow
          icon="delete"
          tone="danger"
          label="Delete account"
          hint="Permanently erase your account and data"
          onClick={() => setDeleteOpen(true)}
        />
      </SettingsSection>

      <ClearCacheModal
        isOpen={cacheOpen}
        onClose={() => setCacheOpen(false)}
        onConfirm={clearCache}
      />
      <DeleteAccountModal
        isOpen={deleteOpen}
        onClose={() => setDeleteOpen(false)}
        onConfirm={deleteAccount}
        coinBalance={user.coin_balance}
      />
    </>
  );
}

/* ================================================================== */
/* 5. Support & About                                                  */
/* ================================================================== */

function SupportSection({ index }: { index: number }) {
  const resetOnboarding = useOnboardingStore((s) => s.reset);
  const [helpOpen, setHelpOpen] = useState(false);
  const [legal, setLegal] = useState<LegalDoc | null>(null);

  return (
    <>
      <SettingsSection icon="help" title="Support & About" index={index}>
        <SettingsRow
          icon="help"
          tone="accent"
          label="Help Center"
          hint="FAQ about coins, features and your account"
          onClick={() => setHelpOpen(true)}
        />
        <SettingsRow
          icon="send"
          tone="accent"
          label="Contact Support"
          hint="Chat with our team on Telegram"
          onClick={() => {
            telegram.haptic("light");
            telegram.openTelegramLink(SUPPORT_TELEGRAM_URL);
          }}
          trailing={
            <Icon name="external-link" size={16} strokeWidth={2} className="shrink-0 text-content-faint" />
          }
        />
        <SettingsRow
          icon="file-text"
          label="Terms of Service"
          hint="Rules for using UniPrism"
          onClick={() => setLegal(TERMS_OF_SERVICE)}
        />
        <SettingsRow
          icon="lock"
          label="Privacy Policy"
          hint="What we collect and why"
          onClick={() => setLegal(PRIVACY_POLICY)}
        />
        <SettingsRow
          icon="play"
          label="Replay intro tour"
          hint="See the welcome walkthrough again"
          onClick={resetOnboarding}
        />
        <SettingsRow
          icon="info"
          tone="gold"
          label="App version"
          hint={`Build ${APP_BUILD}`}
          trailing={<RowValue>v{APP_VERSION}</RowValue>}
        />
      </SettingsSection>

      <HelpCenterModal isOpen={helpOpen} onClose={() => setHelpOpen(false)} />
      <LegalModal doc={legal} onClose={() => setLegal(null)} />
    </>
  );
}
