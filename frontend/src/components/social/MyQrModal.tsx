import { useEffect, useState } from "react";
import { QRCodeSVG } from "qrcode.react";

import { Modal } from "@/components/ui/Modal";
import { Button } from "@/components/ui/Button";
import { Skeleton } from "@/components/ui/Skeleton";
import { Icon } from "@/components/icons";
import { Avatar } from "@/components/social/PostCallModal";
import { socialService } from "@/services/social";
import { useUserStore } from "@/store/userStore";
import { useToastStore } from "@/store/toastStore";
import { telegram } from "@/lib/telegram";

/** QR colors stay fixed in both themes: dark-on-cream scans reliably. */
const QR_FG = "#3A2216";
const QR_BG = "#FFF8EE";

async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    // Older Telegram webviews block the async clipboard API.
    const el = document.createElement("textarea");
    el.value = text;
    el.setAttribute("readonly", "");
    el.style.position = "fixed";
    el.style.opacity = "0";
    document.body.appendChild(el);
    el.select();
    const ok = document.execCommand("copy");
    el.remove();
    return ok;
  }
}

export function MyQrModal({ isOpen, onClose }: { isOpen: boolean; onClose: () => void }) {
  const user = useUserStore((s) => s.user);
  const showToast = useToastStore((s) => s.show);
  const [url, setUrl] = useState<string | null>(null);
  const [error, setError] = useState(false);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!isOpen || url) return;
    setError(false);
    socialService
      .getMyQr()
      .then((r) => setUrl(r.url))
      .catch(() => setError(true));
  }, [isOpen, url]);

  useEffect(() => {
    if (!copied) return;
    const t = setTimeout(() => setCopied(false), 2000);
    return () => clearTimeout(t);
  }, [copied]);

  const name = user?.full_name || (user?.username ? `@${user.username}` : "Student");

  const onCopy = async () => {
    if (!url) return;
    if (await copyText(url)) {
      telegram.hapticNotify("success");
      setCopied(true);
      showToast({ type: "success", title: "Link copied" });
    } else {
      showToast({ type: "error", title: "Could not copy the link" });
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="My QR Code" size="sm">
      <div className="flex flex-col items-center">
        {/* Gold-framed card */}
        <div className="w-full rounded-3xl bg-gold-gradient p-[1.5px] shadow-accent-lg">
          <div className="flex flex-col items-center rounded-[calc(1.5rem-1.5px)] bg-surface-primary px-5 pb-5 pt-6">
            <Avatar name={name} photoUrl={user?.photo_url} size="lg" />
            <p className="mt-3 max-w-full truncate text-base font-bold text-content-primary">{name}</p>
            {user?.username && (
              <p className="text-xs text-content-muted">@{user.username}</p>
            )}

            <div
              className="relative mt-5 rounded-2xl p-3 shadow-sm ring-1 ring-gold/40"
              style={{ backgroundColor: QR_BG }}
            >
              {/* Terracotta corner accents */}
              {["left-0 top-0 border-l-2 border-t-2 rounded-tl-2xl",
                "right-0 top-0 border-r-2 border-t-2 rounded-tr-2xl",
                "left-0 bottom-0 border-l-2 border-b-2 rounded-bl-2xl",
                "right-0 bottom-0 border-r-2 border-b-2 rounded-br-2xl"].map((pos) => (
                <span key={pos} aria-hidden className={`absolute h-6 w-6 border-accent ${pos}`} />
              ))}
              {url ? (
                <QRCodeSVG
                  value={url}
                  size={208}
                  level="M"
                  marginSize={1}
                  fgColor={QR_FG}
                  bgColor={QR_BG}
                  title="Your add-friend QR code"
                />
              ) : error ? (
                <div className="flex h-[208px] w-[208px] flex-col items-center justify-center gap-2 text-center">
                  <Icon name="warning" size={22} className="text-danger" />
                  <p className="text-xs" style={{ color: QR_FG }}>
                    Could not load your code.
                  </p>
                  <button
                    type="button"
                    onClick={() => setUrl(null) /* re-triggers the fetch */}
                    className="text-xs font-semibold text-accent underline"
                  >
                    Try again
                  </button>
                </div>
              ) : (
                <Skeleton className="h-[208px] w-[208px] rounded-xl" />
              )}
            </div>

            <p className="mt-4 flex items-center gap-1.5 text-center text-xs text-content-muted">
              <Icon name="scan" size={14} className="text-gold" />
              Scan with any camera or in UniPrism
            </p>
          </div>
        </div>

        <Button
          fullWidth
          className="mt-4"
          onClick={onCopy}
          disabled={!url}
          leftIcon={<Icon name={copied ? "check" : "copy"} size={16} strokeWidth={2} />}
        >
          {copied ? "Copied" : "Copy Link"}
        </Button>
      </div>
    </Modal>
  );
}
