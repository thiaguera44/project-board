import React from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import { InterfacePreferencesProvider } from './InterfacePreferences';
import './styles.css';
import './accessibility.css';
createRoot(document.getElementById('root')!).render(<React.StrictMode><InterfacePreferencesProvider><App/></InterfacePreferencesProvider></React.StrictMode>);
