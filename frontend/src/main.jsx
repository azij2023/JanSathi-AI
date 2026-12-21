import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import './index.css'
import { previewEnabled } from './dev/preview'

const Root = import.meta.env.DEV && previewEnabled(import.meta.env.DEV, window.location)
  ? React.lazy(() => import('./dev/DocumentPreview.jsx'))
  : import.meta.env.DEV && previewEnabled(import.meta.env.DEV, window.location, 'report')
    ? React.lazy(() => import('./dev/ReportPreview.jsx')) : App

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode><React.Suspense fallback={null}><Root /></React.Suspense></React.StrictMode>,
)
