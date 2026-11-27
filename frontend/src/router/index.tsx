import { Suspense, lazy } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import { useFriendLinkCapture } from "@/hooks/useFriendLinkCapture";
import { StudyInviteBanner } from "@/components/social/StudyInviteBanner";

import { AppShell } from "@/components/layout/AppShell";
import { LoadingScreen } from "@/components/layout/LoadingScreen";
import { ROUTES } from "@/lib/constants";
import SampleEssays from "@/pages/SampleEssays";
import SampleEssayDetail from "@/pages/SampleEssayDetail";

const Home = lazy(() => import("@/pages/Home"));
const Wallet = lazy(() => import("@/pages/Wallet"));
const Shop = lazy(() => import("@/pages/Shop"));
const EssayAudit = lazy(() => import("@/pages/EssayAudit"));
const MatchRate = lazy(() => import("@/pages/MatchRate"));
const Quiz = lazy(() => import("@/pages/Quiz"));
const Profile = lazy(() => import("@/pages/Profile"));
const Scholarships = lazy(() => import("@/pages/Scholarships"));
const Activities = lazy(() => import("@/pages/Activities"));
const UniSpeakHub = lazy(() => import("@/pages/UniSpeakHub"));
const UniSpeakSection = lazy(() => import("@/pages/UniSpeakSection"));
const UniSpeakHistory = lazy(() => import("@/pages/UniSpeakHistory"));
const UniSpeakSessionDetail = lazy(() => import("@/pages/UniSpeakSessionDetail"));
const Deadlines = lazy(() => import("@/pages/Deadlines"));
const Portfolio = lazy(() => import("@/pages/Portfolio"));
const LiveChat = lazy(() => import("@/pages/LiveChat"));
const Settings = lazy(() => import("@/pages/Settings"));
const UniversityDetail = lazy(() => import("@/pages/UniversityDetail"));
const ProfileView = lazy(() => import("@/pages/ProfileView"));
const NotFound = lazy(() => import("@/pages/NotFound"));
const Friends = lazy(() => import("@/pages/Friends"));
const AddFriend = lazy(() => import("@/pages/AddFriend"));
const AIChat = lazy(() => import("@/pages/AIChat"));
const FacultyConnect = lazy(() => import("@/pages/FacultyConnect"));
const Referral = lazy(() => import("@/pages/Referral"));
const Vip = lazy(() => import("@/pages/Vip"));

export function AppRouter() {
  useFriendLinkCapture();
  return (
    <Suspense fallback={<LoadingScreen />}>
      <StudyInviteBanner />
      <Routes>
        {/* Main */}
        <Route path={ROUTES.HOME} element={<AppShell><Home /></AppShell>} />
        <Route path={ROUTES.WALLET} element={<AppShell title="Wallet" showBack><Wallet /></AppShell>} />
        <Route path={ROUTES.SHOP} element={<AppShell title="Shop" showBack><Shop /></AppShell>} />
        <Route path={ROUTES.VIP} element={<AppShell title="VIP Club" showBack><Vip /></AppShell>} />
        <Route path={ROUTES.ESSAY_AUDIT} element={<AppShell title="Essay Audit" showBack><EssayAudit /></AppShell>} />
        <Route path={ROUTES.MATCH_RATE} element={<AppShell title="Match Rate" showBack><MatchRate /></AppShell>} />
        <Route path={ROUTES.QUIZ} element={<AppShell title="Flash Quiz" showBack><Quiz /></AppShell>} />
        <Route path={ROUTES.SCHOLARSHIPS} element={<AppShell title="Scholarships" showBack><Scholarships /></AppShell>} />
        <Route path={ROUTES.ACTIVITIES} element={<AppShell title="Activities" showBack><Activities /></AppShell>} />
        {/* UniSpeak: speaking hub (IELTS, CEFR, Daily Talk, Visa, University interview) */}
        <Route path={ROUTES.UNISPEAK} element={<AppShell title="UniSpeak"><UniSpeakHub /></AppShell>} />
        <Route path={ROUTES.UNISPEAK_HISTORY} element={<AppShell title="UniSpeak History" showBack><UniSpeakHistory /></AppShell>} />
        <Route path={`${ROUTES.UNISPEAK_HISTORY}/:id`} element={<AppShell title="Session" showBack><UniSpeakSessionDetail /></AppShell>} />
        <Route path={`${ROUTES.UNISPEAK}/:section`} element={<AppShell title="UniSpeak" showBack><UniSpeakSection /></AppShell>} />
        {/* Old Speaking Practice / Interview Prep links */}
        <Route path="/speaking" element={<Navigate to={ROUTES.UNISPEAK} replace />} />
        <Route path="/interview" element={<Navigate to={`${ROUTES.UNISPEAK}/admissions`} replace />} />
        <Route path={ROUTES.DEADLINES} element={<AppShell title="Deadlines" showBack><Deadlines /></AppShell>} />
        <Route path={ROUTES.LIVE_CHAT} element={<AppShell title="Study Together" showBack={false}><LiveChat /></AppShell>} />
        <Route path={ROUTES.SETTINGS} element={<AppShell title="Settings" showBack><Settings /></AppShell>} />
        <Route path="/sample-essays" element={<SampleEssays />} />
        <Route path="/sample-essays/:id" element={<SampleEssayDetail />} />

        <Route
          path={ROUTES.FRIENDS}
          element={
            <AppShell title="My Friends" showBack>
            <Friends />
          </AppShell>
          }
        />

        <Route
          path={`${ROUTES.ADD_FRIEND}/:telegram_id`}
          element={
            <AppShell title="Add Friend" showBack>
              <AddFriend />
            </AppShell>
          }
        />

        <Route
          path={ROUTES.AI_CHAT}
          element={
            <AppShell title="Ask AI" showBack>
              <AIChat />
            </AppShell>
          }
        />

        <Route
          path={ROUTES.FACULTY_CONNECT}
          element={
            <AppShell title="Faculty Connect" showBack>
              <FacultyConnect />
            </AppShell>
          }
        />

        <Route
          path={ROUTES.REFERRAL}
          element={
            <AppShell title="Invite Friends" showBack>
              <Referral />
            </AppShell>
          }
        />

        {/* Profile */}
        <Route path={ROUTES.PROFILE} element={<AppShell title="Profile" showBack showSettings><Profile /></AppShell>} />

        {/* Portfolio */}
        <Route path={ROUTES.PORTFOLIO} element={<AppShell title="Portfolio" showBack><Portfolio /></AppShell>} />
        <Route path="/portfolio/:slug" element={<AppShell title="University" showBack><UniversityDetail /></AppShell>} />
        <Route path="/portfolio/profile/:id" element={<AppShell title="Profile" showBack><ProfileView /></AppShell>} />

        {/* 404 — LAST */}
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Suspense>
  );
}
