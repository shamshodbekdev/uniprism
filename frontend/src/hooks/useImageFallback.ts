import { useCallback, useEffect, useState } from "react";

/**
 * Returns the image URL to render, or null when there is none or it failed to
 * load (broken link, blocked host, user removed their Telegram photo). Callers
 * render their default avatar when `src` is null.
 */
export function useImageFallback(url: string | null | undefined) {
  const [failed, setFailed] = useState(false);

  // A new URL deserves a fresh attempt.
  useEffect(() => setFailed(false), [url]);

  const onError = useCallback(() => setFailed(true), []);
  return { src: url && !failed ? url : null, onError };
}
