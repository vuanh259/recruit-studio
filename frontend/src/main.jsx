import React from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import App from './app/App.jsx';
import { AuthProvider, useAuth } from './context/AuthContext.jsx';
import './styles/auth.css';
import { WorkspaceProvider } from './context/WorkspaceContext.jsx';
import ErrorBoundary from './components/ui/ErrorBoundary.jsx';
import '@fontsource-variable/inter/wght.css';
import './styles/tokens.css';
import './styles/global.css';
import './styles/landing.css';
import './styles/workspace.css';
import './styles/evidence.css';
import './styles/select.css';
import './styles/score-explanation.css';
import './styles/rubric.css';
import './styles/brand.css';
import './styles/refresh.css';
import './styles/upgrade.css';
import './styles/guide.css';

function SessionWorkspace({ children }) {
  const { user } = useAuth();
  return <WorkspaceProvider key={user?.id || 'guest'}>{children}</WorkspaceProvider>;
}

createRoot(document.getElementById('root')).render(
  <React.StrictMode><ErrorBoundary><BrowserRouter><AuthProvider><SessionWorkspace><App /></SessionWorkspace></AuthProvider></BrowserRouter></ErrorBoundary></React.StrictMode>,
);
