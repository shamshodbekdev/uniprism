/**
 * Static copy for the Settings page: Help Center FAQ and legal documents.
 * Keep figures in sync with backend/app/core/constants.py.
 */

export interface FaqItem {
  q: string;
  a: string;
}

export const FAQ: FaqItem[] = [
  {
    q: "What is UniPrism?",
    a: "UniPrism is an AI-powered admissions companion inside Telegram. It helps you find universities and scholarships, audit your essays, practice interviews, track deadlines and connect with other applicants.",
  },
  {
    q: "How do coins work?",
    a: "Only two tools cost coins: Essay Audit (25 coins) and Match Rate (15 coins). Everything else — Scholarships, Faculty Connect, Sample Essays, Interview Prep and Activities — is free.",
  },
  {
    q: "How can I earn free coins?",
    a: "Win Flash Quizzes (+2 coins each) and invite friends with your referral link. You get 25 coins for every friend who joins UniPrism and subscribes to our Telegram channel.",
  },
  {
    q: "How do I buy coins?",
    a: "Open Wallet, choose a package (10, 50 or 100 coins) and upload your payment receipt. An admin verifies it and the coins are added to your balance.",
  },
  {
    q: "Why did my name change back?",
    a: "Your display name is synced from Telegram until you set a custom one in Settings → Account. Once you save a custom name, UniPrism keeps it.",
  },
  {
    q: "How do I change my @username?",
    a: "Your username always mirrors your Telegram @handle so friends can find the real you. Change it in Telegram (Settings → Username) and it updates the next time you open UniPrism.",
  },
  {
    q: "What does “Clear cache” remove?",
    a: "It removes data stored on this device only, such as AI Chat history and saved deadlines. You stay signed in, and your account, coins and essays on our servers are not affected.",
  },
  {
    q: "Can I get my account back after deleting it?",
    a: "No. Deletion is permanent and removes your profile, coin balance, transactions, essays, quiz results, friends, messages and referral history. Opening UniPrism again starts a brand-new account.",
  },
];

export interface LegalDoc {
  title: string;
  updated: string;
  intro: string;
  sections: { heading: string; body: string }[];
}

export const TERMS_OF_SERVICE: LegalDoc = {
  title: "Terms of Service",
  updated: "November 2026",
  intro:
    "By opening UniPrism through Telegram you agree to these terms. Please read them carefully.",
  sections: [
    {
      heading: "1. The service",
      body: "UniPrism provides AI-assisted tools for university admissions research and preparation. Results such as match rates, essay feedback and scholarship suggestions are guidance only and do not guarantee admission, funding or any outcome.",
    },
    {
      heading: "2. Your account",
      body: "Your account is linked to your Telegram account. You are responsible for activity on it. One person may hold one account; creating accounts to abuse rewards or referrals is not allowed.",
    },
    {
      heading: "3. Coins",
      body: "Coins are an in-app currency used to unlock premium features. Coins have no cash value, cannot be transferred or withdrawn, and are lost if you delete your account. Purchased coins are credited after manual payment verification.",
    },
    {
      heading: "4. Acceptable use",
      body: "Do not harass other users, send spam, upload unlawful content, attempt to manipulate rewards, or interfere with the service. We may suspend or remove accounts that break these rules.",
    },
    {
      heading: "5. Your content",
      body: "You keep ownership of essays and other content you submit. You grant UniPrism permission to process it solely to provide the features you request, including analysis by AI models.",
    },
    {
      heading: "6. Changes and availability",
      body: "Features, prices and rewards may change. We aim to keep UniPrism available but do not guarantee uninterrupted service.",
    },
    {
      heading: "7. Contact",
      body: "Questions about these terms? Message @uniprism_support on Telegram.",
    },
  ],
};

export const PRIVACY_POLICY: LegalDoc = {
  title: "Privacy Policy",
  updated: "November 2026",
  intro:
    "This policy explains what UniPrism collects, why, and the control you have over it.",
  sections: [
    {
      heading: "What we collect",
      body: "From Telegram: your user ID, name, @username, language and profile photo link. From your use of the app: coin transactions, essays you submit for audit, quiz results, friend connections, direct messages, ratings, referral history and payment receipts you upload.",
    },
    {
      heading: "How we use it",
      body: "To sign you in, run the features you request, maintain your coin balance, prevent reward abuse and provide support. Essays and prompts are sent to our AI provider only to generate your results.",
    },
    {
      heading: "What we never do",
      body: "We do not sell your personal data or use your essays to advertise to you.",
    },
    {
      heading: "On your device",
      body: "UniPrism stores your sign-in token, theme, AI Chat history and saved deadlines in your browser storage. You can remove this anytime with Settings → Clear cache.",
    },
    {
      heading: "Your choices",
      body: "Change your display name and notification preferences in Settings. Delete your account in Settings → Privacy & Security to permanently erase your profile and all associated data from our database, including uploaded receipts.",
    },
    {
      heading: "Contact",
      body: "Privacy questions or requests: message @uniprism_support on Telegram.",
    },
  ],
};
