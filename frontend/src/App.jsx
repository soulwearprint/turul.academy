import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './contexts/AuthContext'
import { LanguageProvider } from './contexts/LanguageContext'
import OfflineBanner from './components/OfflineBanner'
import NarrationBar from './components/NarrationBar'

import LoginPage from './pages/LoginPage'
import OnboardingPage from './pages/OnboardingPage'
import HomePage from './pages/HomePage'
import SubjectsPage from './pages/SubjectsPage'
import TopicsPage from './pages/TopicsPage'
import TopicDetailPage from './pages/TopicDetailPage'
import LessonPage from './pages/LessonPage'
import QuizPage from './pages/QuizPage'
import ProgressPage from './pages/ProgressPage'
import TurulCompanionPage from './pages/TurulCompanionPage'
import ProfilePage from './pages/ProfilePage'
import NatTopicsPage from './pages/NatTopicsPage'
import NatTopicPage from './pages/NatTopicPage'
import NatLessonPage from './pages/NatLessonPage'
import NatTopicQuizPage from './pages/NatTopicQuizPage'
import ReviewPage from './pages/ReviewPage'
import ReportQueuePage from './pages/ReportQueuePage'
import PrivacyPage from './pages/PrivacyPage'
import AgePage from './pages/AgePage'
import DeleteDataPage from './pages/DeleteDataPage'
import FamilyPage from './pages/FamilyPage'
import ChildLoginPage from './pages/ChildLoginPage'

function RequireAuth({ children }) {
  const { session, loading } = useAuth()
  if (loading) return <div className="flex h-screen items-center justify-center text-slate-400">Betöltés...</div>
  if (!session) return <Navigate to="/login" replace />
  return children
}

function RedirectIfAuth({ children }) {
  const { session, loading } = useAuth()
  if (loading) return null
  if (session) return <Navigate to="/" replace />
  return children
}

export default function App() {
  return (
    <LanguageProvider>
      <AuthProvider>
        <BrowserRouter>
          <OfflineBanner />
          <NarrationBar />
          <Routes>
            {/* Public */}
            <Route path="/login" element={<RedirectIfAuth><LoginPage /></RedirectIfAuth>} />
            <Route path="/privacy" element={<PrivacyPage />} />
            {/* Not wrapped in RedirectIfAuth: a child may open the QR link on a device where a parent is signed in */}
            <Route path="/child-login" element={<ChildLoginPage />} />
            <Route path="/c" element={<ChildLoginPage />} />

            {/* Protected */}
            <Route path="/" element={<RequireAuth><HomePage /></RequireAuth>} />
            <Route path="/onboarding" element={<RequireAuth><OnboardingPage /></RequireAuth>} />
            <Route path="/age" element={<RequireAuth><AgePage /></RequireAuth>} />
            <Route path="/subjects" element={<RequireAuth><SubjectsPage /></RequireAuth>} />
            <Route path="/subjects/:subjectId/topics" element={<RequireAuth><TopicsPage /></RequireAuth>} />
            <Route path="/subjects/:subjectId/topics/:topicId" element={<RequireAuth><TopicDetailPage /></RequireAuth>} />
            <Route path="/lessons/:lessonId" element={<RequireAuth><LessonPage /></RequireAuth>} />
            <Route path="/lessons/:lessonId/quiz" element={<RequireAuth><QuizPage /></RequireAuth>} />
            <Route path="/progress" element={<RequireAuth><ProgressPage /></RequireAuth>} />
            <Route path="/review" element={<RequireAuth><ReviewPage /></RequireAuth>} />
            <Route path="/admin/reports" element={<RequireAuth><ReportQueuePage /></RequireAuth>} />
            <Route path="/turul" element={<RequireAuth><TurulCompanionPage /></RequireAuth>} />
            <Route path="/profile" element={<RequireAuth><ProfilePage /></RequireAuth>} />
            <Route path="/family" element={<RequireAuth><FamilyPage /></RequireAuth>} />
            <Route path="/profile/delete" element={<RequireAuth><DeleteDataPage /></RequireAuth>} />

            {/* NAT 3-tier content (preview — topics still is_active=false) */}
            <Route path="/nat" element={<RequireAuth><NatTopicsPage /></RequireAuth>} />
            <Route path="/nat/topics/:topicId" element={<RequireAuth><NatTopicPage /></RequireAuth>} />
            <Route path="/nat/topics/:topicId/quiz" element={<RequireAuth><NatTopicQuizPage /></RequireAuth>} />
            <Route path="/nat/lessons/:lessonId" element={<RequireAuth><NatLessonPage /></RequireAuth>} />

            {/* Fallback */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </LanguageProvider>
  )
}
