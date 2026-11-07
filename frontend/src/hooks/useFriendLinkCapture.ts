import { useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";

import { telegram } from "@/lib/telegram";
import { ROUTES } from "@/lib/constants";
import { telegramIdFromFriendCode } from "@/services/social";

/** Read at module load: the router may rewrite the URL before we mount. */
const LAUNCH_FRIEND_ID = telegramIdFromFriendCode(telegram.getStartParam());

/**
 * Mini App launched with a `friend_<id>` start param (t.me/<bot>/<app>?startapp=…)
 * → open the add-friend page once. The bot's `/start friend_<id>` path links
 * to /add-friend/<id> directly, so this only covers direct Mini App links.
 */
export function useFriendLinkCapture() {
  const navigate = useNavigate();
  const done = useRef(false);

  useEffect(() => {
    if (done.current || LAUNCH_FRIEND_ID === null) return;
    done.current = true;
    navigate(`${ROUTES.ADD_FRIEND}/${LAUNCH_FRIEND_ID}`, { replace: true });
  }, [navigate]);
}
