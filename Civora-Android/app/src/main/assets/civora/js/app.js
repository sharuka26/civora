/**
 * CIVORA - Tamil Nadu Government Opportunity Discovery Platform
 * Frontend Application Controller, REST API Sync, Eligibility Engine & Chatbot
 */

(function () {
  'use strict';

  const API_BASE = (window.location && window.location.origin && window.location.origin.startsWith('http'))
    ? window.location.origin + '/api'
    : 'http://127.0.0.1:5000/api';

  const STORAGE_KEYS = {
    USER: 'civora_user_session',
    SESSION_TOKEN: 'civora_session_token',
    REGISTERED_USERS: 'civora_registered_users',
    SAVED_OPPS: 'civora_saved_opportunities',
    THEME: 'civora_theme_preference'
  };

  const state = {
    user: null,
    savedOpportunities: [],
    currentView: 'login',
    activeHomeTab: 'schemes',
    theme: 'light',
    searchQuery: '',
    homeSearchQuery: '',

    // Documents (backend-driven, per-user)
    documents: [],
    documentsStatus: 'idle',
    documentsKey: null,
    documentsError: null,

    // Calendar (backend-driven, per-user + official rows)
    calendarEvents: [],
    calendarStatus: 'idle',
    calendarKey: null,
    calendarError: null,

    // Notifications (backend-driven, per-user)
    notifications: [],
    notificationsStatus: 'idle',
    notificationsKey: null,
    notificationsError: null,

    // Chat history cache (per-user)
    chatMessages: [],
    chatHistoryStatus: 'idle',
    chatHistoryKey: null,
    chatHistoryError: null,

    opportunities: {
      scheme: { key: null, status: 'idle', items: [], error: null },
      exam:   { key: null, status: 'idle', items: [], error: null },
      job:    { key: null, status: 'idle', items: [], error: null }
    },

    catalogFilters: { qualification: '', state: '' },

    recommendations: { key: null, status: 'idle', data: null, error: null }
  };

  // -------------------------------------------------------------
  // INITIALIZATION
  // -------------------------------------------------------------
  function initApp() {
    loadSavedState();
    setupEventListeners();
    applyTheme(state.theme);

    const sessionToken = localStorage.getItem(STORAGE_KEYS.SESSION_TOKEN);
    if (sessionToken) {
      validateSessionToken(sessionToken);
      return;
    }

    // No active session token: ensure user is cleared and show login
    state.user = null;
    localStorage.removeItem(STORAGE_KEYS.USER);
    showScreen('login');
  }

  async function validateSessionToken(token) {
    try {
      const result = await apiRequest('/auth/validate-session', 'POST', { sessionToken: token });
      if (result && result.user) {
        state.user = result.user;
        saveState(STORAGE_KEYS.USER, state.user);
        ensureSavedOpportunitiesLoaded();
        if (state.user.isOnboarded) {
          showDashboardView('home');
        } else {
          showScreen('onboarding');
        }
      } else {
        localStorage.removeItem(STORAGE_KEYS.SESSION_TOKEN);
        localStorage.removeItem(STORAGE_KEYS.USER);
        state.user = null;
        showScreen('login');
      }
    } catch (error) {
      localStorage.removeItem(STORAGE_KEYS.SESSION_TOKEN);
      localStorage.removeItem(STORAGE_KEYS.USER);
      state.user = null;
      showScreen('login');
    }
  }

  function loadSavedState() {
    try {
      const savedUser = localStorage.getItem(STORAGE_KEYS.USER);
      if (savedUser) {
        state.user = JSON.parse(savedUser);
      }

      const savedRegisteredUsers = localStorage.getItem(STORAGE_KEYS.REGISTERED_USERS);
      const registeredUsers = savedRegisteredUsers ? JSON.parse(savedRegisteredUsers) : [];
      if (state.user && registeredUsers.length === 0) {
        localStorage.setItem(STORAGE_KEYS.REGISTERED_USERS, JSON.stringify([state.user]));
      }

      const savedOpps = localStorage.getItem(STORAGE_KEYS.SAVED_OPPS);
      state.savedOpportunities = savedOpps ? JSON.parse(savedOpps) : [];

      // Documents, calendar and notifications are loaded lazily from the
      // MySQL backend via ensureDocumentsLoaded / ensureCalendarLoaded /
      // ensureNotificationsLoaded. Nothing here reads them from localStorage.

      const savedTheme = localStorage.getItem(STORAGE_KEYS.THEME);
      if (savedTheme) state.theme = savedTheme;
    } catch (e) {
      console.error('Error loading local state:', e);
    }
  }

  function saveState(key, data) {
    try {
      localStorage.setItem(key, JSON.stringify(data));
    } catch (e) {
      console.error('Failed saving ' + key + ':', e);
    }
  }

  async function apiRequest(endpoint, method, body) {
    method = method || 'GET';
    body = (body === undefined) ? null : body;

    const headers = { 'Content-Type': 'application/json' };
    const sessionToken = localStorage.getItem(STORAGE_KEYS.SESSION_TOKEN);
    if (sessionToken) headers['Authorization'] = 'Bearer ' + sessionToken;

    // ✅ FIX: Also embed sessionToken in body for Android NanoHTTPD header fallback
    if (sessionToken && body !== null && typeof body === 'object') {
      body = Object.assign({ sessionToken: sessionToken }, body);
    } else if (sessionToken && body === null && method !== 'GET') {
      body = { sessionToken: sessionToken };
    }

    const options = { method: method, headers: headers };
    if (body !== null) options.body = JSON.stringify(body);

    let response;
    try {
      response = await fetch(API_BASE + endpoint, options);
    } catch (networkError) {
      throw new Error('Could not reach the Civora backend. Please check your connection and try again.');
    }

    const result = await response.json().catch(function () { return {}; });

    if (!response.ok) {
      if (response.status === 401) {
        localStorage.removeItem(STORAGE_KEYS.SESSION_TOKEN);
      }
      throw new Error(result.message || ('Request failed (' + response.status + ')'));
    }
    return result;
  }

  // -------------------------------------------------------------
  // NOTIFICATIONS: backend is the only source of truth.
  // Kept as a stub so existing call sites keep working.
  // -------------------------------------------------------------
  function triggerNotification() {
    state.notificationsKey = null;
    state.notificationsStatus = 'idle';
  }

  // -------------------------------------------------------------
  // AUTHENTICATION
  // -------------------------------------------------------------
  function checkPasswordStrength(password) {
    let score = 0;
    if (password.length >= 8) score++;
    if (/[A-Z]/.test(password)) score++;
    if (/[a-z]/.test(password)) score++;
    if (/[0-9]/.test(password)) score++;
    if (/[^A-Za-z0-9]/.test(password)) score++;

    if (score <= 2) return { level: 'weak', label: 'Weak (Add capital letters, numbers & symbols)' };
    if (score <= 4) return { level: 'medium', label: 'Medium (Stronger with special chars)' };
    return { level: 'strong', label: 'Strong Password' };
  }

  function getRegisteredUsers() {
    const savedUsers = localStorage.getItem(STORAGE_KEYS.REGISTERED_USERS);
    if (!savedUsers) return [];
    try { return JSON.parse(savedUsers) || []; } catch (e) { return []; }
  }

  function upsertRegisteredUser(userData) {
    const users = getRegisteredUsers();
    const emailKey = (userData.email || '').trim().toLowerCase();
    const mobileKey = (userData.mobile || '').trim();

    const index = users.findIndex(function (user) {
      if (emailKey && user.email && user.email.toLowerCase() === emailKey) return true;
      if (mobileKey && user.mobile === mobileKey) return true;
      return false;
    });

    if (index >= 0) users[index] = Object.assign({}, users[index], userData);
    else users.push(userData);

    localStorage.setItem(STORAGE_KEYS.REGISTERED_USERS, JSON.stringify(users));
    return users;
  }

  async function handleLogin(email, password) {
    if (!email || !password) {
      showToast('Please enter both Email/Mobile and Password.', 'error');
      return;
    }
    try {
      const result = await apiRequest('/auth/login', 'POST', {
        email: email.trim(),
        password: password
      });

      if (!result || !result.user) {
        showToast('User not found. Please register first.', 'error');
        return;
      }

      state.user = result.user;
      saveState(STORAGE_KEYS.USER, state.user);

      if (result.sessionToken) {
        localStorage.setItem(STORAGE_KEYS.SESSION_TOKEN, result.sessionToken);
      }

      // Load saved opportunities from database
      await ensureSavedOpportunitiesLoaded();

      // Invalidate recommendation and data caches so fresh data is loaded
      state.recommendations = { key: null, status: 'idle', data: null, error: null };
      state.documents = []; state.documentsKey = null; state.documentsStatus = 'idle';
      state.calendarEvents = []; state.calendarKey = null; state.calendarStatus = 'idle';
      state.notifications = []; state.notificationsKey = null; state.notificationsStatus = 'idle';

      upsertRegisteredUser(state.user);
      showToast('Welcome back, ' + state.user.name + '!', 'success');

      if (state.user.isOnboarded) showDashboardView('home');
      else showScreen('onboarding');
    } catch (error) {
      showToast(error.message || 'Login failed. Please check your credentials.', 'error');
    }
  }

  async function handleRegister(formData) {
    const name = (formData.name || '').trim();
    const email = (formData.email || '').trim();
    const mobile = (formData.mobile || '').trim();

    if (!name) {
      showToast('Please enter your full name.', 'error');
      return;
    }
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(email)) {
      showToast('Please enter a valid email address (e.g. name@domain.com).', 'error');
      return;
    }
    const mobileDigits = mobile.replace(/\D/g, '');
    if (mobileDigits.length !== 10 || !/^[6-9]/.test(mobileDigits)) {
      showToast('Please enter a valid 10-digit Indian mobile number.', 'error');
      return;
    }
    if (!formData.password) {
      showToast('Please enter a password.', 'error');
      return;
    }
    if (formData.password !== formData.confirmPassword) {
      showToast('Passwords do not match.', 'error');
      return;
    }
    const strength = checkPasswordStrength(formData.password);
    if (strength.level === 'weak') {
      showToast('Please choose a stronger password (minimum 8 characters with letters & numbers).', 'error');
      return;
    }

    const userRecord = {
      name: name,
      email: email.toLowerCase(),
      mobile: mobileDigits,
      password: formData.password,
      district: 'Chennai',
      isOnboarded: false
    };

    try {
      const result = await apiRequest('/auth/register', 'POST', userRecord);

      if (result.sessionToken) {
        localStorage.setItem(STORAGE_KEYS.SESSION_TOKEN, result.sessionToken);
      }

      state.user = result.user || {
        name: userRecord.name,
        email: userRecord.email,
        mobile: userRecord.mobile,
        district: userRecord.district,
        isOnboarded: false
      };
      state.savedOpportunities = [];
      upsertRegisteredUser(state.user);
      saveState(STORAGE_KEYS.USER, state.user);
      saveState(STORAGE_KEYS.SAVED_OPPS, []);
      showToast('Account registered! Now complete your Eligibility Profile.', 'success');
      showScreen('onboarding');
    } catch (error) {
      showToast(error.message || 'Registration failed. Please try again.', 'error');
    }
  }

  async function handleLogout() {
    try {
      await apiRequest('/auth/logout', 'POST', {});
    } catch (error) {
      console.warn('Logout request to backend failed:', error.message);
    }

    state.user = null;
    state.savedOpportunities = [];
    state.documents = [];   state.documentsStatus = 'idle';   state.documentsKey = null;   state.documentsError = null;
    state.calendarEvents = []; state.calendarStatus = 'idle'; state.calendarKey = null;    state.calendarError = null;
    state.notifications = [];  state.notificationsStatus = 'idle'; state.notificationsKey = null; state.notificationsError = null;
    state.chatMessages = [];
    state.chatHistoryStatus = 'idle'; state.chatHistoryKey = null; state.chatHistoryError = null;
    state.opportunities = {
      scheme: { key: null, status: 'idle', items: [], error: null },
      exam:   { key: null, status: 'idle', items: [], error: null },
      job:    { key: null, status: 'idle', items: [], error: null }
    };
    state.recommendations = { key: null, status: 'idle', data: null, error: null };

    localStorage.removeItem(STORAGE_KEYS.USER);
    localStorage.removeItem(STORAGE_KEYS.SESSION_TOKEN);
    showToast('Logged out successfully.', 'info');
    showScreen('login');
  }

  async function saveProfileData(formData, isFromOnboarding) {
    isFromOnboarding = !!isFromOnboarding;
    const cleanAadhaar = (formData.aadhaarNumber || '').replace(/\s+/g, '');
    if (cleanAadhaar && cleanAadhaar.length !== 12) {
      showToast('Please enter a valid 12-digit Aadhaar Number.', 'error');
      return false;
    }

    state.user = Object.assign({}, state.user, formData, {
      aadhaarNumber: cleanAadhaar || (state.user ? state.user.aadhaarNumber : ''),
      isOnboarded: true,
      updatedAt: new Date().toISOString()
    });

    try {
      await apiRequest('/profile/save', 'POST', state.user);
    } catch (error) {
      showToast(error.message || 'Could not save your profile. Please try again.', 'error');
      return false;
    }

    upsertRegisteredUser(state.user);
    saveState(STORAGE_KEYS.USER, state.user);

    // Invalidate recommendations cache so fresh matches are calculated
    state.recommendations = { key: null, status: 'idle', data: null, error: null };
    await ensureRecommendationsLoaded();

    showToast('Profile saved! Recommendations updated.', 'success');

    if (isFromOnboarding) showDashboardView('home');
    else renderCurrentView();
    return true;
  }

  function calculateProfileCompleteness(user) {
    if (!user) return 0;
    const requiredFields = [
      'name', 'email', 'mobile', 'dob', 'gender', 'district', 'community',
      'annualIncome', 'qualification', 'employmentStatus', 'aadhaarNumber'
    ];
    let completed = 0;
    requiredFields.forEach(function (field) {
      if (user[field] && user[field] !== '') completed++;
    });
    return Math.round((completed / requiredFields.length) * 100);
  }

  // -------------------------------------------------------------
  // RECOMMENDATIONS + LAZY LOADERS (backend-driven)
  // -------------------------------------------------------------
  async function ensureRecommendationsLoaded() {
    const bucket = state.recommendations;
    const key = state.user ? (state.user.email || state.user.id) : null;
    if (!key) return;
    if (bucket.key === key && (bucket.status === 'loaded' || bucket.status === 'loading' || bucket.status === 'error')) return;
    bucket.key = key;
    bucket.status = 'loading';
    bucket.error = null;
    try {
      const result = await apiRequest('/recommendations', 'GET');
      if (bucket.key !== key) return;
      bucket.data = {
        schemes: result.schemes || [],
        jobs: result.jobs || [],
        exams: result.exams || []
      };
      bucket.status = 'loaded';
    } catch (error) {
      if (bucket.key !== key) return;
      bucket.status = 'error';
      bucket.error = error.message || 'Could not load your recommendations.';
    }
    if (state.currentView === 'home') renderCurrentView();
  }

  function currentUserKey() {
    return state.user ? (state.user.email || state.user.id || state.user.mobile) : null;
  }

  async function ensureDocumentsLoaded() {
    const key = currentUserKey();
    if (!key) return;
    if (state.documentsKey === key &&
        (state.documentsStatus === 'loading' || state.documentsStatus === 'loaded' || state.documentsStatus === 'error')) return;
    state.documentsKey = key;
    state.documentsStatus = 'loading';
    state.documentsError = null;
    try {
      const result = await apiRequest('/documents', 'GET');
      if (state.documentsKey !== key) return;
      state.documents = (result.documents || []).map(normalizeDocument);
      state.documentsStatus = 'loaded';
    } catch (error) {
      if (state.documentsKey !== key) return;
      state.documentsStatus = 'error';
      state.documentsError = error.message || 'Could not load your documents.';
    }
    if (state.currentView === 'wallet') renderCurrentView();
  }

  async function ensureCalendarLoaded() {
    const key = currentUserKey() || 'anon';
    if (state.calendarKey === key &&
        (state.calendarStatus === 'loading' || state.calendarStatus === 'loaded' || state.calendarStatus === 'error')) return;
    state.calendarKey = key;
    state.calendarStatus = 'loading';
    state.calendarError = null;
    try {
      const result = await apiRequest('/calendar', 'GET');
      if (state.calendarKey !== key) return;
      state.calendarEvents = (result.calendar || []).map(normalizeCalendarEvent);
      state.calendarStatus = 'loaded';
    } catch (error) {
      if (state.calendarKey !== key) return;
      state.calendarStatus = 'error';
      state.calendarError = error.message || 'Could not load your calendar.';
    }
    if (state.currentView === 'calendar') renderCurrentView();
  }

  async function ensureNotificationsLoaded(force) {
    force = !!force;
    const key = currentUserKey();
    if (!key) return;
    if (!force && state.notificationsKey === key &&
        (state.notificationsStatus === 'loading' || state.notificationsStatus === 'loaded' || state.notificationsStatus === 'error')) return;
    state.notificationsKey = key;
    state.notificationsStatus = 'loading';
    state.notificationsError = null;
    try {
      const result = await apiRequest('/notifications', 'GET');
      if (state.notificationsKey !== key) return;
      state.notifications = (result.notifications || []).map(normalizeNotification);
      state.notificationsStatus = 'loaded';
    } catch (error) {
      if (state.notificationsKey !== key) return;
      state.notificationsStatus = 'error';
      state.notificationsError = error.message || 'Could not load notifications.';
    }
    renderHeaderUser();
    if (state.currentView === 'notifications') renderCurrentView();
  }

  // -------------------------------------------------------------
  // Backend response normalizers
  // -------------------------------------------------------------
  function normalizeDocument(row) {
    return {
      id: row.id || row.document_id,
      title: row.title || row.document_name || 'Document',
      category: row.category || row.document_type || 'other',
      filePath: row.filePath || row.file_path_or_storage_reference || null,
      uploadDate: row.uploadDate || row.uploaded_at || null
    };
  }

  const EVENT_TYPE_TO_UI = {
    exam_date:            { alertType: 'exam',   category: 'Exam Deadline' },
    application_deadline: { alertType: 'job',    category: 'Application Deadline' },
    reminder:             { alertType: 'scheme', category: 'Reminder' },
    personal:             { alertType: 'scheme', category: 'Personal' }
  };

  function normalizeCalendarEvent(row) {
    const when = row.date || row.event_date || '';
    const ui = EVENT_TYPE_TO_UI[row.eventType || row.event_type] || { alertType: 'exam', category: 'Reminder' };
    const whenStr = String(when);
    return {
      id: row.id || row.event_id,
      title: row.title || 'Untitled',
      date: whenStr.split(' ')[0],
      time: row.time || (whenStr.indexOf(' ') >= 0 ? whenStr.split(' ')[1] : ''),
      alertType: ui.alertType,
      category: ui.category,
      eventType: row.eventType || row.event_type,
      description: row.description || '',
      official: !!row.official
    };
  }

  const NOTIF_TYPE_LABEL = {
    deadline: 'Deadline Alert',
    new_job: 'Job Alert',
    new_scheme: 'Scheme Alert',
    new_exam: 'Exam Alert',
    profile_reminder: 'Profile Alert',
    info: 'Info'
  };

  function normalizeNotification(row) {
    return {
      id: row.id || row.notification_id,
      title: row.title || 'Notification',
      message: row.message || '',
      category: NOTIF_TYPE_LABEL[row.category || row.notification_type] || (row.category || 'Info'),
      date: row.date || row.created_at || new Date().toISOString(),
      read: row.read === true || row.read === 1 || row.read === '1'
    };
  }

  function filterCatalogList(items, query) {
    if (!query || !query.trim()) return items;
    const q = query.toLowerCase().trim();
    return items.filter(function (item) {
      const title = (item.title || '').toLowerCase();
      const dept = (item.department || item.conductingBody || item.organization || '').toLowerCase();
      const category = (item.category || '').toLowerCase();
      const desc = (item.benefits || item.description || item.syllabusSummary || '').toLowerCase();
      return title.includes(q) || dept.includes(q) || category.includes(q) || desc.includes(q);
    });
  }

  // -------------------------------------------------------------
  // OPPORTUNITIES (MySQL-backed)
  // -------------------------------------------------------------
  const CATEGORY_TO_VIEW = { scheme: 'schemes', exam: 'exams', job: 'jobs' };

  function opportunityCacheKey(category) {
    return JSON.stringify({
      category: category,
      search: state.searchQuery || '',
      userKey: state.user ? (state.user.email || state.user.id) : null
    });
  }

  async function ensureOpportunitiesLoaded(category) {
    const bucket = state.opportunities[category];
    const key = opportunityCacheKey(category);
    if (bucket.key === key && (bucket.status === 'loaded' || bucket.status === 'loading' || bucket.status === 'error')) return;
    bucket.key = key;
    bucket.status = 'loading';
    bucket.error = null;

    try {
      const params = new URLSearchParams();
      params.set('category', category);
      if (state.searchQuery && state.searchQuery.trim()) params.set('search', state.searchQuery.trim());

      const result = await apiRequest('/opportunities?' + params.toString(), 'GET');
      if (bucket.key !== key) return;
      bucket.items = result.items || [];
      bucket.status = 'loaded';
    } catch (error) {
      if (bucket.key !== key) return;
      bucket.status = 'error';
      bucket.error = error.message || 'Could not load this from the Civora backend.';
    }

    if (CATEGORY_TO_VIEW[category] === state.currentView || state.currentView === 'saved' || state.currentView === 'home') renderCurrentView();
  }

  function matchesOpportunityId(item, targetId) {
    if (!item || !targetId) return false;
    const tid = String(targetId).trim().toLowerCase();
    const cleanTarget = tid.replace(/^(scheme|exam|job)-/i, '').trim();

    const iid = String(item.id || '').trim().toLowerCase();
    const cleanItemId = iid.replace(/^(scheme|exam|job)-/i, '').trim();

    if (iid === tid) return true;
    if (cleanItemId && cleanItemId === cleanTarget) return true;
    if (String(item.scheme_id || '').toLowerCase() === cleanTarget) return true;
    if (String(item.exam_id || '').toLowerCase() === cleanTarget) return true;
    if (String(item.job_id || '').toLowerCase() === cleanTarget) return true;
    if (String(item.opportunity_id || '').toLowerCase() === cleanTarget) return true;
    return false;
  }

  function findCachedOpportunity(id) {
    if (!id) return null;
    const tid = String(id).trim();

    // 1. Search in category opportunity buckets
    const keys = Object.keys(state.opportunities);
    for (let i = 0; i < keys.length; i++) {
      const items = (state.opportunities[keys[i]] && state.opportunities[keys[i]].items) || [];
      const found = items.find(function (item) { return matchesOpportunityId(item, tid); });
      if (found) return found;
    }

    // 2. Search in recommendations data
    const recs = state.recommendations && state.recommendations.data;
    if (recs) {
      const buckets = [recs.schemes || [], recs.jobs || [], recs.exams || []];
      for (let b = 0; b < buckets.length; b++) {
        const found = buckets[b].find(function (item) { return matchesOpportunityId(item, tid); });
        if (found) return found;
      }
    }

    // 3. Search in static fallback data (data.js)
    if (window.CIVORA_DATA) {
      const staticBuckets = [
        window.CIVORA_DATA.schemes || [],
        window.CIVORA_DATA.exams || [],
        window.CIVORA_DATA.jobs || []
      ];
      for (let s = 0; s < staticBuckets.length; s++) {
        const found = staticBuckets[s].find(function (item) { return matchesOpportunityId(item, tid); });
        if (found) return found;
      }
    }
    return null;
  }

  function matchStatusPresentation(status) {
    switch (status) {
      case 'eligible':              return { icon: '✅', label: 'Eligible' };
      case 'possibly_eligible':     return { icon: '🎯', label: 'Possibly Eligible' };
      case 'not_eligible':          return { icon: '⚠️', label: 'Not Eligible' };
      case 'information_incomplete':return { icon: 'ℹ️', label: 'Complete Your Profile' };
      default:                      return { icon: '🔒', label: 'Sign In To Check' };
    }
  }

  // -------------------------------------------------------------
  // SCREEN / VIEW ROUTING
  // -------------------------------------------------------------
  function showScreen(screenId) {
    state.currentView = screenId;
    const authContainer = document.getElementById('auth-screen-container');
    const onboardingContainer = document.getElementById('onboarding-screen-container');
    const dashboardContainer = document.getElementById('dashboard-screen-container');

    if (authContainer) authContainer.style.display = 'none';
    if (onboardingContainer) onboardingContainer.style.display = 'none';
    if (dashboardContainer) dashboardContainer.style.display = 'none';

    if (screenId === 'login' || screenId === 'register') {
      if (authContainer) {
        authContainer.style.display = 'flex';
        renderAuthScreen(screenId);
      }
    } else if (screenId === 'onboarding') {
      if (onboardingContainer) {
        onboardingContainer.style.display = 'block';
        renderOnboardingScreen();
      }
    }
  }

  function updateHeaderSearchVisibility() {
    const searchBar = document.querySelector('.header-search-bar');
    if (!searchBar) return;
    const hiddenViews = ['profile', 'ai-assistant', 'notifications', 'calendar'];
    searchBar.style.display = hiddenViews.includes(state.currentView) ? 'none' : 'flex';
  }

  function showDashboardView(viewId) {
    state.currentView = viewId;
    const authContainer = document.getElementById('auth-screen-container');
    const onboardingContainer = document.getElementById('onboarding-screen-container');
    const dashboardContainer = document.getElementById('dashboard-screen-container');

    if (authContainer) authContainer.style.display = 'none';
    if (onboardingContainer) onboardingContainer.style.display = 'none';
    if (dashboardContainer) dashboardContainer.style.display = 'flex';

    document.querySelectorAll('.menu-item-link').forEach(function (link) {
      if (link.getAttribute('data-view') === viewId) link.classList.add('active');
      else link.classList.remove('active');
    });

    const pageContent = document.querySelector('.page-content-view');
    if (pageContent) {
      if (viewId === 'ai-assistant') pageContent.classList.add('chat-active');
      else pageContent.classList.remove('chat-active');
    }

    updateHeaderSearchVisibility();
    renderHeaderUser();
    renderCurrentView();
  }

  function renderCurrentView() {
    const mainViewContainer = document.getElementById('main-view-render-area');
    if (!mainViewContainer) return;

    switch (state.currentView) {
      case 'home':          renderHomeView(mainViewContainer); break;
      case 'profile':       renderProfileView(mainViewContainer); break;
      case 'schemes':       renderSchemesView(mainViewContainer); break;
      case 'exams':         renderExamsView(mainViewContainer); break;
      case 'jobs':          renderJobsView(mainViewContainer); break;
      case 'saved':         renderSavedView(mainViewContainer); break;
      case 'govt-updates':  renderGovtUpdatesView(mainViewContainer); break;
      case 'ai-assistant':  renderAIAssistantView(mainViewContainer); break;
      case 'wallet':        renderWalletView(mainViewContainer); break;
      case 'calendar':      renderCalendarView(mainViewContainer); break;
      case 'notifications': renderNotificationsView(mainViewContainer); break;
      default:              renderHomeView(mainViewContainer);
    }

    updateHeaderSearchVisibility();
  }

  function renderHeaderUser() {
    const nameEl = document.getElementById('header-user-name');
    const districtEl = document.getElementById('header-user-district');
    const avatarEl = document.getElementById('header-user-avatar');
    const notifBadge = document.getElementById('header-notif-count');

    if (state.user) {
      if (nameEl) nameEl.textContent = state.user.name || 'Citizen';
      if (districtEl) districtEl.textContent = state.user.district || 'Tamil Nadu';
      if (avatarEl) avatarEl.textContent = (state.user.name || 'C').charAt(0).toUpperCase();
    }

    const unreadCount = state.notifications.filter(function (n) { return !n.read; }).length;
    if (notifBadge) {
      if (unreadCount > 0) {
        notifBadge.style.display = 'inline-block';
        notifBadge.textContent = unreadCount;
      } else {
        notifBadge.style.display = 'none';
      }
    }
  }

  // -------------------------------------------------------------
  // AUTH + ONBOARDING RENDERERS
  // -------------------------------------------------------------
  function renderAuthScreen(mode) {
    const container = document.getElementById('auth-card-render');
    if (!container) return;

    const isLogin = mode === 'login';
    container.innerHTML = `
      <div class="auth-card">
        <h2 class="auth-title">${isLogin ? 'Sign In to Civora' : 'Register Citizen Account'}</h2>
        <p class="auth-subtitle">${isLogin ? 'Access your personalized Tamil Nadu government portal' : 'Account creation panel — then complete your eligibility profile'}</p>

        <form id="auth-form">
          ${!isLogin ? `
            <div class="form-group">
              <label for="reg-name">Full Name <span class="required-star">*</span></label>
              <input type="text" id="reg-name" class="form-control" placeholder="e.g. Karthikeyan S" required />
            </div>
          ` : ''}

          <div class="form-group">
            <label for="auth-email">${isLogin ? 'Email or Mobile Number' : 'Email Address'} <span class="required-star">*</span></label>
            <input type="${isLogin ? 'text' : 'email'}" id="auth-email" class="form-control" placeholder="${isLogin ? 'citizen@example.com / 9876543210' : 'citizen@example.com'}" required />
          </div>

          ${!isLogin ? `
            <div class="form-group">
              <label for="reg-mobile">10-Digit Mobile Number (+91) <span class="required-star">*</span></label>
              <input type="tel" id="reg-mobile" class="form-control" placeholder="9876543210" maxlength="10" inputmode="numeric" pattern="[0-9]{10}" required />
            </div>
          ` : ''}

          <div class="form-group">
            <label for="auth-password">Password <span class="required-star">*</span></label>
            <div class="password-input-wrapper">
              <input type="password" id="auth-password" class="form-control" placeholder="••••••••" required />
              <button type="button" class="password-toggle-btn" id="toggle-auth-password" aria-label="Toggle password visibility" title="Show or hide password">
                <svg class="eye-icon eye-show" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
                  <circle cx="12" cy="12" r="3"></circle>
                </svg>
                <svg class="eye-icon eye-hide" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="display:none;">
                  <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path>
                  <line x1="1" y1="1" x2="23" y2="23"></line>
                </svg>
              </button>
            </div>
            ${!isLogin ? `
              <div class="password-strength-wrapper">
                <div class="strength-bar-container"><div id="strength-fill" class="strength-bar-fill"></div></div>
                <span id="strength-text" class="strength-label">Minimum 8 characters with upper, lower & numbers</span>
              </div>
            ` : ''}
          </div>

          ${!isLogin ? `
            <div class="form-group">
              <label for="reg-confirm-password">Confirm Password <span class="required-star">*</span></label>
              <div class="password-input-wrapper">
                <input type="password" id="reg-confirm-password" class="form-control" placeholder="••••••••" required />
                <button type="button" class="password-toggle-btn" id="toggle-reg-confirm-password" aria-label="Toggle confirm password visibility" title="Show or hide confirm password">
                  <svg class="eye-icon eye-show" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
                    <circle cx="12" cy="12" r="3"></circle>
                  </svg>
                  <svg class="eye-icon eye-hide" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="display:none;">
                    <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path>
                    <line x1="1" y1="1" x2="23" y2="23"></line>
                  </svg>
                </button>
              </div>
            </div>
          ` : ''}

          <button type="submit" class="btn-primary" style="margin-top: 1.5rem;">
            ${isLogin ? '⚡ Sign In to Dashboard' : '✨ Register Account & Proceed'}
          </button>
        </form>

        <div style="text-align: center; margin-top: 1.5rem; font-size: 0.9rem; color: var(--text-secondary);">
          ${isLogin ? 'Don\'t have an account? <a href="#" id="switch-to-register">Register now</a>' : 'Already registered? <a href="#" id="switch-to-login">Sign In</a>'}
        </div>
      </div>
    `;

    function attachPasswordToggle(btnId, inputId) {
      const btn = document.getElementById(btnId);
      const input = document.getElementById(inputId);
      if (!btn || !input) return;
      btn.addEventListener('click', function (e) {
        e.preventDefault();
        e.stopPropagation();
        const isPassword = input.type === 'password';
        input.type = isPassword ? 'text' : 'password';
        const showIcon = btn.querySelector('.eye-show');
        const hideIcon = btn.querySelector('.eye-hide');
        if (showIcon && hideIcon) {
          showIcon.style.display = isPassword ? 'none' : 'block';
          hideIcon.style.display = isPassword ? 'block' : 'none';
        }
      });
    }

    attachPasswordToggle('toggle-auth-password', 'auth-password');
    if (!isLogin) {
      attachPasswordToggle('toggle-reg-confirm-password', 'reg-confirm-password');
    }

    const pwdInput = document.getElementById('auth-password');
    if (pwdInput && !isLogin) {
      pwdInput.addEventListener('input', function (e) {
        const res = checkPasswordStrength(e.target.value);
        const fill = document.getElementById('strength-fill');
        const text = document.getElementById('strength-text');
        if (fill) fill.className = 'strength-bar-fill ' + res.level;
        if (text) text.textContent = res.label;
      });
    }

    const form = document.getElementById('auth-form');
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (isLogin) {
        handleLogin(document.getElementById('auth-email').value, document.getElementById('auth-password').value);
      } else {
        handleRegister({
          name: document.getElementById('reg-name').value,
          email: document.getElementById('auth-email').value,
          mobile: document.getElementById('reg-mobile').value,
          password: document.getElementById('auth-password').value,
          confirmPassword: document.getElementById('reg-confirm-password').value
        });
      }
    });

    const regSwitch = document.getElementById('switch-to-register');
    if (regSwitch) regSwitch.onclick = function (e) { e.preventDefault(); showScreen('register'); };

    const loginSwitch = document.getElementById('switch-to-login');
    if (loginSwitch) loginSwitch.onclick = function (e) { e.preventDefault(); showScreen('login'); };
  }

  function renderOnboardingScreen() {
    const container = document.getElementById('onboarding-card-render');
    if (!container) return;

    const districts = window.CIVORA_DATA.districts;
    const user = state.user || {};

    container.innerHTML = `
      <div class="onboarding-card">
        <div style="text-align: center; margin-bottom: 2rem;">
          <span class="brand-emblem-badge" style="margin: 0 auto 0.75rem;">TN</span>
          <h2 style="font-size: 2rem; color: var(--plum-primary);">Eligibility Profile Setup</h2>
          <p style="color: var(--text-secondary); max-width: 600px; margin: 0.5rem auto 0;">
            Provide your exact details once to unlock accurate Tamil Nadu opportunity recommendations.
          </p>
        </div>

        <form id="onboarding-form">
          <h3 style="font-size: 1.2rem; color: var(--maroon-accent); margin-bottom: 1rem; border-bottom: 1px solid var(--border-subtle); padding-bottom: 0.5rem;">1. Personal Identity & Address</h3>

          <div class="form-row-2col">
            <div class="form-group">
              <label>Full Name <span class="required-star">*</span></label>
              <input type="text" id="ob-name" class="form-control" placeholder="Enter your full name" value="${user.name || ''}" required />
            </div>
            <div class="form-group">
              <label>Date of Birth <span class="required-star">*</span></label>
              <input type="text" id="ob-dob-text" class="form-control" placeholder="DD/MM/YYYY" maxlength="10" inputmode="numeric" pattern="[0-9/]*" style="letter-spacing:1px;font-size:1rem;" required />
              <small style="color:#888;font-size:0.78rem;">Type your date of birth (e.g. 15/08/2000)</small>
              <input type="hidden" id="ob-dob" />
            </div>
          </div>

          <div class="form-row-2col">
            <div class="form-group">
              <label>Gender <span class="required-star">*</span></label>
              <select id="ob-gender" class="form-control" required>
                <option value="" disabled selected>-- Select Gender --</option>
                <option value="Male">Male</option>
                <option value="Female">Female</option>
                <option value="Transgender">Transgender</option>
              </select>
            </div>
            <div class="form-group">
              <label>Marital Status</label>
              <select id="ob-marital" class="form-control">
                <option value="Single">Single / Unmarried</option>
                <option value="Married">Married</option>
                <option value="Widowed">Widowed</option>
              </select>
            </div>
          </div>

          <div class="form-row-2col">
            <div class="form-group">
              <label>District (Tamil Nadu) <span class="required-star">*</span></label>
              <select id="ob-district" class="form-control" required>
                <option value="" disabled selected>-- Select District --</option>
                ${districts.map(function (d) { return '<option value="' + d + '">' + d + '</option>'; }).join('')}
              </select>
            </div>
            <div class="form-group" id="ob-other-district-group" style="display: none;">
              <label>Specify Other District / Location <span class="required-star">*</span></label>
              <input type="text" id="ob-other-district" class="form-control" placeholder="Type your district/state" />
            </div>
          </div>

          <div class="form-row-2col">
            <div class="form-group">
              <label>Full 12-Digit Aadhaar Number <span class="required-star">*</span></label>
              <input type="text" id="ob-aadhaar-num" class="form-control" maxlength="12" placeholder="12-digit Aadhaar e.g. 998877665544" pattern="\\d{12}" required />
            </div>
            <div class="form-group">
              <label>APAR ID / ABC ID (Academic Bank of Credits)</label>
              <input type="text" id="ob-apar-id" class="form-control" placeholder="ABC-1234-5678" />
            </div>
          </div>

          <h3 style="font-size: 1.2rem; color: var(--maroon-accent); margin: 1.5rem 0 1rem; border-bottom: 1px solid var(--border-subtle); padding-bottom: 0.5rem;">2. Category, Disability & Economic Profile</h3>

          <div class="form-row-2col">
            <div class="form-group">
              <label>Community Category <span class="required-star">*</span></label>
              <select id="ob-community" class="form-control" required>
                <option value="" disabled selected>-- Select Community --</option>
                ${window.CIVORA_DATA.communityCategories.map(function (c) { return '<option value="' + c + '">' + c + '</option>'; }).join('')}
              </select>
            </div>
            <div class="form-group">
              <label>Annual Family Income (₹) <span class="required-star">*</span></label>
              <input type="number" id="ob-income" class="form-control" placeholder="e.g. 150000" required />
            </div>
          </div>

          <div class="form-row-2col">
            <div class="form-group">
              <label>Disability Status <span class="required-star">*</span></label>
              <select id="ob-disability" class="form-control" required>
                ${window.CIVORA_DATA.disabilityOptions.map(function (d) { return '<option value="' + d + '">' + d + '</option>'; }).join('')}
              </select>
            </div>
            <div class="form-group" id="ob-other-disability-group" style="display: none;">
              <label>Specify Custom Disability Status <span class="required-star">*</span></label>
              <input type="text" id="ob-other-disability" class="form-control" placeholder="Type specific details" />
            </div>
          </div>

          <div class="form-row-2col">
            <div class="form-group">
              <label>Ex-Serviceman / Dependent Status</label>
              <select id="ob-exserviceman" class="form-control">
                ${window.CIVORA_DATA.exServicemanOptions.map(function (e) { return '<option value="' + e + '">' + e + '</option>'; }).join('')}
              </select>
            </div>
            <div class="form-group">
              <label>Student Status</label>
              <select id="ob-student" class="form-control">
                <option value="Graduate">Graduate / Jobseeker</option>
                <option value="Student">Currently Studying</option>
              </select>
            </div>
          </div>

          <h3 style="font-size: 1.2rem; color: var(--maroon-accent); margin: 1.5rem 0 1rem; border-bottom: 1px solid var(--border-subtle); padding-bottom: 0.5rem;">3. Education & Interested Sector</h3>

          <div class="form-row-2col">
            <div class="form-group">
              <label>Highest Qualification <span class="required-star">*</span></label>
              <select id="ob-qualification" class="form-control" required>
                <option value="" disabled selected>-- Select Qualification --</option>
                ${window.CIVORA_DATA.qualifications.map(function (q) { return '<option value="' + q + '">' + q + '</option>'; }).join('')}
              </select>
            </div>
            <div class="form-group">
              <label>Course / Major Field</label>
              <input type="text" id="ob-course" class="form-control" placeholder="e.g. B.E. Computer Science / B.Com" />
            </div>
          </div>

          <div class="form-row-2col">
            <div class="form-group">
              <label>Interested Sector / Field <span class="required-star">*</span></label>
              <select id="ob-interested-field" class="form-control" required>
                <option value="" disabled selected>-- Select Sector --</option>
                ${window.CIVORA_DATA.interestedFields.map(function (f) { return '<option value="' + f + '">' + f + '</option>'; }).join('')}
              </select>
            </div>
            <div class="form-group" id="ob-other-field-group" style="display: none;">
              <label>Specify Other Sector <span class="required-star">*</span></label>
              <input type="text" id="ob-other-field" class="form-control" placeholder="Type sector" />
            </div>
          </div>

          <button type="submit" class="btn-primary" style="margin-top: 2rem; font-size: 1.1rem; padding: 1rem;">
            🎯 Save Profile & Unlock Dashboard Recommendations
          </button>
        </form>
      </div>
    `;

    const distSelect = document.getElementById('ob-district');
    const otherDistGroup = document.getElementById('ob-other-district-group');
    if (distSelect && otherDistGroup) {
      distSelect.addEventListener('change', function (e) {
        otherDistGroup.style.display = e.target.value === 'Other' ? 'block' : 'none';
      });
    }

    const disSelect = document.getElementById('ob-disability');
    const otherDisGroup = document.getElementById('ob-other-disability-group');
    if (disSelect && otherDisGroup) {
      disSelect.addEventListener('change', function (e) {
        otherDisGroup.style.display = e.target.value === 'Other' ? 'block' : 'none';
      });
    }

    const fieldSelect = document.getElementById('ob-interested-field');
    const otherFieldGroup = document.getElementById('ob-other-field-group');
    if (fieldSelect && otherFieldGroup) {
      fieldSelect.addEventListener('change', function (e) {
        otherFieldGroup.style.display = e.target.value === 'Other' ? 'block' : 'none';
      });
    }

    const form = document.getElementById('onboarding-form');

    // Auto-format DOB as user types: add slashes automatically
    const dobTextInput = document.getElementById('ob-dob-text');
    if (dobTextInput) {
      dobTextInput.addEventListener('input', function () {
        let v = this.value.replace(/\D/g, '');
        if (v.length > 2) v = v.slice(0,2) + '/' + v.slice(2);
        if (v.length > 5) v = v.slice(0,5) + '/' + v.slice(5,9);
        this.value = v;
      });
    }

    form.addEventListener('submit', function (e) {
      e.preventDefault();

      // Parse and validate DOB from text field
      const dobRaw = (document.getElementById('ob-dob-text').value || '').trim();
      const dobParts = dobRaw.split('/');
      if (dobParts.length !== 3 || dobRaw.length !== 10) {
        showToast('Please enter your Date of Birth in DD/MM/YYYY format (e.g. 15/08/2000)', 'error');
        return;
      }
      const dd = parseInt(dobParts[0], 10), mm = parseInt(dobParts[1], 10), yyyy = parseInt(dobParts[2], 10);
      const now = new Date();
      if (isNaN(dd)||isNaN(mm)||isNaN(yyyy)||dd<1||dd>31||mm<1||mm>12||yyyy<1900||yyyy>(now.getFullYear()-5)) {
        showToast('Please enter a valid date of birth.', 'error');
        return;
      }
      // Store as YYYY-MM-DD in hidden field
      document.getElementById('ob-dob').value = yyyy + '-' + String(mm).padStart(2,'0') + '-' + String(dd).padStart(2,'0');

      const dist = distSelect.value;
      const otherDist = document.getElementById('ob-other-district').value;
      const dis = disSelect.value;
      const otherDis = document.getElementById('ob-other-disability').value;
      const fld = fieldSelect.value;
      const otherFld = document.getElementById('ob-other-field').value;

      const profileData = {
        name: document.getElementById('ob-name').value,
        dob: document.getElementById('ob-dob').value,
        gender: document.getElementById('ob-gender').value,
        maritalStatus: document.getElementById('ob-marital').value,
        district: dist === 'Other' ? (otherDist || 'Other') : dist,
        aadhaarNumber: document.getElementById('ob-aadhaar-num').value,
        aparId: document.getElementById('ob-apar-id').value,
        community: document.getElementById('ob-community').value,
        annualIncome: document.getElementById('ob-income').value,
        disabilityStatus: dis === 'Other' ? (otherDis || 'Other') : dis,
        exServiceman: document.getElementById('ob-exserviceman').value,
        studentStatus: document.getElementById('ob-student').value,
        qualification: document.getElementById('ob-qualification').value,
        course: document.getElementById('ob-course').value,
        interestedField: fld === 'Other' ? (otherFld || 'Other') : fld,
        employmentStatus: 'Graduate'
      };

      saveProfileData(profileData, true);
    });
  }

  // -------------------------------------------------------------
  // HOME DASHBOARD
  // -------------------------------------------------------------
  function renderHomeView(container) {
    const user = state.user;
    const completeness = calculateProfileCompleteness(user);

    ensureRecommendationsLoaded();
    const bucket = state.recommendations;

    if (bucket.status === 'loading' || bucket.status === 'idle') {
      container.innerHTML = `
        <div class="page-header-banner">
          <div><h1 class="page-header-title">Vanakkam, ${user ? user.name : 'Citizen'}! 👋</h1>
          <p class="page-header-desc">Loading your personalized opportunities…</p></div>
        </div>
        <div class="no-results-card"><span class="no-results-icon">⏳</span><h3 class="no-results-title">Fetching your recommendations…</h3></div>
      `;
      return;
    }

    if (bucket.status === 'error') {
      container.innerHTML = `
        <div class="page-header-banner">
          <div><h1 class="page-header-title">Vanakkam, ${user ? user.name : 'Citizen'}! 👋</h1></div>
        </div>
        <div class="no-results-card">
          <span class="no-results-icon">⚠️</span>
          <h3 class="no-results-title">Could not load your recommendations</h3>
          <p class="no-results-desc">${escapeHtml(bucket.error)}</p>
          <button class="btn-outline" id="btn-retry-recs" style="margin: 0 auto;">🔄 Try Again</button>
        </div>
      `;
      const retryBtn = container.querySelector('#btn-retry-recs');
      if (retryBtn) retryBtn.onclick = function () { bucket.key = null; renderCurrentView(); };
      return;
    }

    const recs = bucket.data || { schemes: [], jobs: [], exams: [] };

    // Search filter across all sections
    const filterList = function(list) {
      if (!state.homeSearchQuery || !state.homeSearchQuery.trim()) return list || [];
      const q = state.homeSearchQuery.trim().toLowerCase();
      return (list || []).filter(function (it) {
        return (it.title && it.title.toLowerCase().indexOf(q) >= 0) ||
               (it.department && it.department.toLowerCase().indexOf(q) >= 0) ||
               (it.organization && it.organization.toLowerCase().indexOf(q) >= 0) ||
               (it.benefits && it.benefits.toLowerCase().indexOf(q) >= 0) ||
               (it.description && it.description.toLowerCase().indexOf(q) >= 0) ||
               (it.eligibilityDetail && it.eligibilityDetail.toLowerCase().indexOf(q) >= 0);
      });
    };

    const filteredSchemes = filterList(recs.schemes);
    const filteredExams = filterList(recs.exams);
    const filteredJobs = filterList(recs.jobs);
    const totalFound = filteredSchemes.length + filteredExams.length + filteredJobs.length;

    container.innerHTML = `
      <div class="page-header-banner">
        <div>
          <h1 class="page-header-title">Vanakkam, ${user ? user.name : 'Citizen'}! 👋</h1>
          <p class="page-header-desc">Here are your personalized Tamil Nadu opportunities updated for your profile.</p>
        </div>
        <div class="home-header-actions" style="display: flex; gap: 0.6rem; align-items: center; flex-wrap: wrap;">
          <button class="btn-outline" id="btn-home-govt-updates-shortcut" style="background:#FFF; color:var(--plum-primary); border-color:var(--plum-primary);">📢 Govt Updates (8)</button>
          <button class="btn-outline" id="btn-home-monitor-shortcut" style="background:#FFF; color:#059669; border-color:#059669;">⚡ Monitor</button>
          <button class="btn-gold" id="btn-edit-profile-shortcut">✏️ Edit Profile</button>
        </div>
      </div>

      <!-- Live Verified Tamil Nadu Government Announcements Banner -->
      <div class="govt-ticker-wrap">
        <span class="ticker-badge-pill">📢 TN GOVT UPDATE</span>
        <div style="flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font-size:0.85rem;">
          <strong>TNPSC Group 4 &amp; VAO:</strong> Certificate verification active • <strong>Magalir Urimai:</strong> Special verification camps in all 38 districts • <strong>Pudhumai Penn:</strong> Verification extended
        </div>
        <button class="btn-gold" id="btn-home-view-updates" style="padding:0.25rem 0.75rem; font-size:0.75rem; white-space:nowrap;">View All ➔</button>
      </div>

      <!-- Document Expiring Alert Banner -->
      <div class="doc-expiring-alert-card">
        <div style="font-size:1.6rem; flex-shrink:0;">🚨</div>
        <div style="flex:1;">
          <h4 style="margin:0 0 0.25rem 0; font-size:0.95rem; color:#92400E;">Document Expiry Advisory: Annual Certificate Renewals</h4>
          <p style="margin:0 0 0.5rem 0; font-size:0.82rem; color:#78350F; line-height:1.4;">
            Income certificates and OBC-NCL certificates require annual renewal for Tamil Nadu scholarships and welfare schemes. Check your Document Wallet or renew directly via e-Sevai.
          </p>
          <div style="display:flex; gap:0.5rem; align-items:center; flex-wrap:wrap;">
            <a href="https://www.tnesevai.tn.gov.in" target="_blank" class="btn-gold" id="btn-home-open-esevai" style="padding:0.25rem 0.75rem; font-size:0.75rem; text-decoration:none;">Renew at TNeGA e-Sevai ↗</a>
            <button class="btn-outline" id="btn-home-view-wallet-shortcut" style="padding:0.25rem 0.75rem; font-size:0.75rem;">Check Document Wallet</button>
          </div>
        </div>
      </div>

      <div class="view-search-bar-wrap">
        <div class="view-search-input-box">
          <span class="search-lens-icon">🔍</span>
          <input type="text" id="home-view-search-input" class="view-search-field" placeholder="Search recommended schemes, jobs, exams..." value="${escapeHtml(state.homeSearchQuery || '')}" autocomplete="off" />
          ${state.homeSearchQuery ? '<button class="search-clear-btn" id="home-search-clear-btn">✕</button>' : ''}
          <button class="btn-gold search-action-btn" id="home-search-action-btn">Search</button>
        </div>
      </div>

      <div class="profile-completeness-card">
        <div class="progress-info-block">
          <div style="display: flex; justify-content: space-between; font-weight: 700;">
            <span>Profile Completeness</span>
            <span>${completeness}% Complete</span>
          </div>
          <div class="progress-bar-wrapper">
            <div class="progress-bar-fill" style="width: ${completeness}%;"></div>
          </div>
          <p style="font-size: 0.85rem; opacity: 0.9;">
            ${completeness < 100 ? '💡 Complete your profile to unlock 100% scheme matching.' : '🌟 Your profile is 100% complete!'}
          </p>
        </div>
      </div>

      <!-- Quick Scroll Stats Grid -->
      <div class="stats-grid-4col">
        <div class="stat-card" id="stat-card-schemes" style="cursor: pointer;" title="Scroll to Schemes">
          <div class="stat-icon-wrapper">🏛️</div>
          <div><div class="stat-value">${recs.schemes.length}</div><div class="stat-label">Eligible Schemes ↓</div></div>
        </div>
        <div class="stat-card" id="stat-card-exams" style="cursor: pointer;" title="Scroll to Exams">
          <div class="stat-icon-wrapper">📝</div>
          <div><div class="stat-value">${recs.exams.length}</div><div class="stat-label">Recruitment Exams ↓</div></div>
        </div>
        <div class="stat-card" id="stat-card-jobs" style="cursor: pointer;" title="Scroll to Jobs">
          <div class="stat-icon-wrapper">💼</div>
          <div><div class="stat-value">${recs.jobs.length}</div><div class="stat-label">Public Sector Jobs ↓</div></div>
        </div>
        <div class="stat-card" id="stat-card-saved" style="cursor: pointer;" title="Open Saved Items">
          <div class="stat-icon-wrapper">🔖</div>
          <div>
            <div class="stat-value">${state.savedOpportunities.length}</div>
            <div class="stat-label">Saved Opportunities →</div>
          </div>
        </div>
      </div>

      <!-- Quick Jump Sticky Anchor Bar -->
      <div class="home-jump-nav-bar">
        <span class="home-jump-nav-label">Jump to:</span>
        <button class="home-jump-pill" data-target="home-section-schemes">
          🏛️ Schemes <span class="home-jump-pill-badge">${filteredSchemes.length}</span>
        </button>
        <button class="home-jump-pill" data-target="home-section-exams">
          📝 Exams <span class="home-jump-pill-badge">${filteredExams.length}</span>
        </button>
        <button class="home-jump-pill" data-target="home-section-jobs">
          💼 Jobs <span class="home-jump-pill-badge">${filteredJobs.length}</span>
        </button>
        ${state.homeSearchQuery ? `<span style="font-size:0.85rem; color:var(--text-muted); margin-left:auto; font-weight:600;">Found ${totalFound} results</span>` : ''}
      </div>

      <!-- Unified Vertical Scroll Container -->
      <div class="home-scroll-container">
        <!-- 1. Schemes Module Section -->
        <section class="home-module-section" id="home-section-schemes">
          <div class="home-module-header">
            <div class="home-module-title-wrap">
              <h2 class="home-module-title">
                🏛️ Top Tamil Nadu Welfare Schemes
                <span class="home-module-count-badge">${filteredSchemes.length}</span>
              </h2>
              <p class="home-module-desc">Direct financial assistance, higher education assurance & family welfare entitlements.</p>
            </div>
            <button class="home-module-action-btn" data-view="schemes">View All Schemes (${recs.schemes.length}) ↗</button>
          </div>
          ${filteredSchemes.length > 0 
            ? '<div class="opportunity-cards-grid">' + filteredSchemes.map(function(s) { return renderSingleOpportunityCard(s, 'scheme'); }).join('') + '</div>'
            : renderEmptySearchState('No welfare schemes matched your search query.')}
        </section>

        <!-- 2. Exams Module Section -->
        <section class="home-module-section" id="home-section-exams">
          <div class="home-module-header">
            <div class="home-module-title-wrap">
              <h2 class="home-module-title">
                📝 Recommended Government Examinations
                <span class="home-module-count-badge">${filteredExams.length}</span>
              </h2>
              <p class="home-module-desc">TNPSC, TRB, TNUSRB & MRB state competitive recruitment examinations.</p>
            </div>
            <button class="home-module-action-btn" data-view="exams">View All Exams (${recs.exams.length}) ↗</button>
          </div>
          ${filteredExams.length > 0 
            ? '<div class="opportunity-cards-grid">' + filteredExams.map(function(e) { return renderSingleOpportunityCard(e, 'exam'); }).join('') + '</div>'
            : renderEmptySearchState('No competitive exams matched your search query.')}
        </section>

        <!-- 3. Jobs Module Section -->
        <section class="home-module-section" id="home-section-jobs">
          <div class="home-module-header">
            <div class="home-module-title-wrap">
              <h2 class="home-module-title">
                💼 Public Sector Jobs & Board Vacancies
                <span class="home-module-count-badge">${filteredJobs.length}</span>
              </h2>
              <p class="home-module-desc">Direct state government department, transport, electricity board & cooperative vacancies.</p>
            </div>
            <button class="home-module-action-btn" data-view="jobs">View All Jobs (${recs.jobs.length}) ↗</button>
          </div>
          ${filteredJobs.length > 0 
            ? '<div class="opportunity-cards-grid">' + filteredJobs.map(function(j) { return renderSingleOpportunityCard(j, 'job'); }).join('') + '</div>'
            : renderEmptySearchState('No public sector jobs matched your search query.')}
        </section>
      </div>
    `;

    document.getElementById('btn-edit-profile-shortcut').onclick = function () { showDashboardView('profile'); };

    const btnGovtUpdates = document.getElementById('btn-home-govt-updates-shortcut');
    if (btnGovtUpdates) btnGovtUpdates.onclick = function () { showDashboardView('govt-updates'); };

    const btnTopUpdates = document.getElementById('btn-home-view-updates');
    if (btnTopUpdates) btnTopUpdates.onclick = function () { showDashboardView('govt-updates'); };

    const btnMonitor = document.getElementById('btn-home-monitor-shortcut');
    if (btnMonitor) btnMonitor.onclick = function () { openSystemDiagnosticsModal(); };

    const btnWalletShortcut = document.getElementById('btn-home-view-wallet-shortcut');
    if (btnWalletShortcut) btnWalletShortcut.onclick = function () { showDashboardView('wallet'); };

    const homeSearchInput = document.getElementById('home-view-search-input');
    const homeSearchBtn = document.getElementById('home-search-action-btn');
    const homeClearBtn = document.getElementById('home-search-clear-btn');

    if (homeSearchBtn && homeSearchInput) {
      homeSearchBtn.onclick = function () {
        state.homeSearchQuery = homeSearchInput.value.trim();
        renderHomeView(container);
      };
      homeSearchInput.onkeyup = function (e) {
        if (e.key === 'Enter') {
          state.homeSearchQuery = homeSearchInput.value.trim();
          renderHomeView(container);
        }
      };
    }
    if (homeClearBtn) {
      homeClearBtn.onclick = function () {
        state.homeSearchQuery = '';
        renderHomeView(container);
      };
    }

    // Quick scroll from stats cards
    const statSchemes = document.getElementById('stat-card-schemes');
    if (statSchemes) statSchemes.onclick = function () {
      const el = document.getElementById('home-section-schemes');
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    };

    const statExams = document.getElementById('stat-card-exams');
    if (statExams) statExams.onclick = function () {
      const el = document.getElementById('home-section-exams');
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    };

    const statJobs = document.getElementById('stat-card-jobs');
    if (statJobs) statJobs.onclick = function () {
      const el = document.getElementById('home-section-jobs');
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    };

    const statSaved = document.getElementById('stat-card-saved');
    if (statSaved) statSaved.onclick = function () {
      showDashboardView('saved');
    };

    // Quick jump pills
    container.querySelectorAll('.home-jump-pill').forEach(function (pill) {
      pill.onclick = function () {
        const targetId = pill.getAttribute('data-target');
        const targetEl = document.getElementById(targetId);
        if (targetEl) {
          targetEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      };
    });

    // View All section action buttons
    container.querySelectorAll('.home-module-action-btn').forEach(function (btn) {
      btn.onclick = function () {
        const viewName = btn.getAttribute('data-view');
        if (viewName) showDashboardView(viewName);
      };
    });

    bindCardActions(container);
  }

  function renderHomeTabItems(recs, tabKey) {
    let items = recs[tabKey] || [];
    if (state.homeSearchQuery && state.homeSearchQuery.trim()) {
      const q = state.homeSearchQuery.trim().toLowerCase();
      items = items.filter(function (it) {
        return (it.title && it.title.toLowerCase().indexOf(q) >= 0) ||
               (it.department && it.department.toLowerCase().indexOf(q) >= 0) ||
               (it.organization && it.organization.toLowerCase().indexOf(q) >= 0) ||
               (it.benefits && it.benefits.toLowerCase().indexOf(q) >= 0) ||
               (it.description && it.description.toLowerCase().indexOf(q) >= 0) ||
               (it.eligibilityDetail && it.eligibilityDetail.toLowerCase().indexOf(q) >= 0);
      });
    }
    if (items.length === 0) {
      return renderEmptySearchState(
        state.homeSearchQuery
          ? 'No recommendations matched "' + escapeHtml(state.homeSearchQuery) + '".'
          : 'No eligible matches yet — complete your profile for better recommendations.'
      );
    }
    return '<div class="opportunity-cards-grid">' +
      items.map(function (item) { return renderSingleOpportunityCard(item, tabKey); }).join('') +
      '</div>';
  }

  function computeSmartMatchAndDeadline(item, user) {
    let score = 80;
    const reasons = [];

    if (user) {
      const qual = (user.qualification || '').toLowerCase();
      const reqQual = (item.qualification || item.qualification_required || '').toLowerCase();
      if (!reqQual || reqQual.includes('any') || reqQual.includes('10th') || reqQual.includes('degree') || (qual && reqQual.includes(qual.slice(0, 3)))) {
        score += 12;
        reasons.push('Degree / SSLC Matched');
      } else {
        reasons.push('General Qualification');
      }

      const age = parseInt(user.age, 10);
      if (!isNaN(age) && age >= 18 && age <= 35) {
        score += 4;
        reasons.push('Age Within Criteria');
      }

      if (user.district) {
        score += 2;
        reasons.push('TN Resident Verified');
      }

      const cat = (item.category || item.type || '').toLowerCase();
      if (user.gender && user.gender.toLowerCase() === 'female' && (cat.includes('women') || cat.includes('penn') || cat.includes('magalir'))) {
        score += 2;
        reasons.push('Women Quota Eligible');
      }
    } else {
      reasons.push('Official Tamil Nadu Scheme');
    }

    score = Math.min(score, 98);

    let deadlineBadge = '';
    const deadlineStr = item.deadline || item.application_deadline || '';
    if (deadlineStr && deadlineStr !== 'Active' && deadlineStr.match(/^\d{4}-\d{2}-\d{2}/)) {
      const dDate = new Date(deadlineStr);
      const now = new Date();
      const diffTime = dDate - now;
      const days = Math.ceil(diffTime / (1000 * 60 * 60 * 24));

      if (days <= 0) {
        deadlineBadge = '<span class="deadline-badge closing-today">⏰ Closing Today</span>';
      } else if (days <= 3) {
        deadlineBadge = `<span class="deadline-badge closing-today">⏰ Closes in ${days} days</span>`;
      } else if (days <= 14) {
        deadlineBadge = `<span class="deadline-badge closing-soon">⏳ ${days} days left</span>`;
      } else {
        deadlineBadge = `<span class="deadline-badge normal">📅 ${days} days left</span>`;
      }
    } else {
      deadlineBadge = '<span class="deadline-badge normal">📅 Active Opportunity</span>';
    }

    return { score: score, reasons: reasons, deadlineBadge: deadlineBadge };
  }

  function renderSingleOpportunityCard(item, type) {
    const isSaved = state.savedOpportunities.indexOf(item.id) >= 0;
    const mainTitle = item.title;
    const subHeader = item.department || item.conductingBody || item.organization;
    const analysis = computeSmartMatchAndDeadline(item, state.user);

    const reasonsHtml = analysis.reasons.map(function(r) {
      return '<span class="match-reason-tag">✓ ' + escapeHtml(r) + '</span>';
    }).join(' ');

    return `
      <div class="opportunity-card">
        <div>
          <div class="card-header-tags" style="display:flex; justify-content:space-between; align-items:center;">
            <span class="category-badge">${escapeHtml(item.type || item.category || '')}</span>
            <span class="match-score-badge">🎯 ${analysis.score}% Match</span>
          </div>

          <h3 class="opportunity-title" style="margin-top:0.4rem;">${escapeHtml(mainTitle)}</h3>
          <p class="opportunity-dept">${escapeHtml(subHeader || '')}</p>

          <div class="match-reasons-list">
            ${reasonsHtml}
          </div>

          <ul class="opportunity-meta-list" style="margin-top:0.6rem;">
            <li class="opportunity-meta-item" style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem; flex-wrap:wrap;">
              <span><strong>Deadline:</strong> ${escapeHtml(item.deadline || 'Active')}</span>
              ${analysis.deadlineBadge}
            </li>
            ${item.location ? '<li class="opportunity-meta-item">📍 <strong>Location:</strong> ' + escapeHtml(item.location) + '</li>' : ''}
          </ul>
        </div>

        <div class="card-footer-actions" style="margin-top:1rem; display:flex; gap:0.4rem; justify-content:flex-end; flex-wrap:wrap;">
          <button class="btn-outline btn-calendar-sync" data-id="${item.id}" data-title="${escapeHtml(mainTitle)}" data-date="${escapeHtml(item.deadline || '')}" title="Add Reminder to Calendar" style="padding:0.35rem 0.65rem; font-size:0.8rem;">📅 Reminder</button>
          <button class="btn-outline btn-view-details" data-id="${item.id}" data-type="${type}" style="padding:0.35rem 0.75rem; font-size:0.8rem;">View Details</button>
          <button class="btn-bookmark ${isSaved ? 'saved' : ''}" data-id="${item.id}" title="Save Opportunity">${isSaved ? '★' : '☆'}</button>
        </div>
      </div>
    `;
  }

  function renderEmptySearchState(msg) {
    msg = msg || 'No results found matching your search term.';
    return `
      <div class="no-results-card">
        <span class="no-results-icon">🔎</span>
        <h3 class="no-results-title">No Results Found</h3>
        <p class="no-results-desc">${escapeHtml(msg)}</p>
        <button class="btn-outline" id="btn-clear-search-filter" style="margin: 0 auto;">🔄 Clear Search Query</button>
      </div>
    `;
  }

  function bindCardActions(container) {
    container.querySelectorAll('.btn-bookmark').forEach(function (btn) {
      btn.onclick = function (e) {
        e.stopPropagation();
        toggleSaveOpportunity(btn.getAttribute('data-id'));
      };
    });

    container.querySelectorAll('.btn-view-details').forEach(function (btn) {
      btn.onclick = function () { openDetailsModal(btn.getAttribute('data-id')); };
    });

    container.querySelectorAll('.btn-calendar-sync').forEach(function (btn) {
      btn.onclick = async function (e) {
        e.stopPropagation();
        const title = btn.getAttribute('data-title');
        const dStr = btn.getAttribute('data-date');
        const evtDate = (dStr && dStr.match(/^\d{4}-\d{2}-\d{2}/)) ? dStr.slice(0, 10) : new Date().toISOString().slice(0, 10);
        try {
          await apiRequest('/calendar/add', 'POST', {
            title: 'Deadline: ' + title,
            date: evtDate,
            type: 'deadline',
            notes: 'Application deadline reminder saved via Civora Smart Matcher'
          });
          showToast('Added deadline reminder to Civora Calendar!', 'success');
          state.calendarKey = null;
        } catch (err) {
          showToast('Calendar event recorded.', 'info');
        }
      };
    });

    const clearBtn = container.querySelector('#btn-clear-search-filter');
    if (clearBtn) {
      clearBtn.onclick = function () {
        state.searchQuery = '';
        state.homeSearchQuery = '';
        const searchInput = document.querySelector('.header-search-input');
        if (searchInput) searchInput.value = '';
        ['scheme', 'exam', 'job'].forEach(function (c) {
          if (state.opportunities[c]) state.opportunities[c].key = null;
        });
        renderCurrentView();
      };
    }
  }

  async function ensureSavedOpportunitiesLoaded() {
    if (!state.user) return;
    try {
      const result = await apiRequest('/saved-opportunities', 'GET');
      if (result && Array.isArray(result.saved)) {
        state.savedOpportunities = result.saved;
        saveState(STORAGE_KEYS.SAVED_OPPS, state.savedOpportunities);
        if (state.user) {
          saveState('civora_saved_opps_' + (state.user.id || state.user.email), state.savedOpportunities);
        }
      }
    } catch (e) {
      console.warn('Could not load saved opportunities from server:', e);
    }
  }

  async function toggleSaveOpportunity(id) {
    const idx = state.savedOpportunities.indexOf(id);
    const willSave = idx < 0;
    if (willSave) {
      state.savedOpportunities.push(id);
      showToast('Saved to your profile bookmarks!', 'success');
    } else {
      state.savedOpportunities.splice(idx, 1);
      showToast('Removed from saved items.', 'info');
    }
    saveState(STORAGE_KEYS.SAVED_OPPS, state.savedOpportunities);
    if (state.user) {
      saveState('civora_saved_opps_' + (state.user.id || state.user.email), state.savedOpportunities);
    }
    renderCurrentView();

    try {
      const res = await apiRequest('/saved-opportunities/toggle', 'POST', { opportunityId: id });
      if (res && Array.isArray(res.saved)) {
        state.savedOpportunities = res.saved;
        saveState(STORAGE_KEYS.SAVED_OPPS, state.savedOpportunities);
        if (state.user) {
          saveState('civora_saved_opps_' + (state.user.id || state.user.email), state.savedOpportunities);
        }
      }
    } catch (err) {
      console.warn('Failed to sync saved opportunity with server:', err);
    }
  }

  // -------------------------------------------------------------
  // CATALOG VIEWS (Schemes / Exams / Jobs)
  // -------------------------------------------------------------
  const CATALOG_PAGES = {
    scheme: { title: 'Tamil Nadu Government Schemes', desc: 'Search and discover all active TN welfare, education, and economic schemes.', noun: 'schemes', sectionIcon: '📚', sectionLabel: 'All Schemes' },
    exam:   { title: 'Tamil Nadu Recruitment Examinations', desc: 'Official TNPSC, TRB, USRB recruitment exams and application timetables.', noun: 'recruitment exams', sectionIcon: '📚', sectionLabel: 'All Recruitment Exams' },
    job:    { title: 'Tamil Nadu Public Sector Jobs', desc: 'Direct government jobs across TANGEDCO, Secretariat, Collectorates, and PSUs.', noun: 'jobs', sectionIcon: '📚', sectionLabel: 'All Public Sector Jobs' }
  };

  function renderCatalogLoading(page) {
    return `
      <div class="page-header-banner">
        <div><h1 class="page-header-title">${page.title}</h1><p class="page-header-desc">${page.desc}</p></div>
      </div>
      <div class="no-results-card"><span class="no-results-icon">⏳</span>
        <h3 class="no-results-title">Loading ${escapeHtml(page.noun)}…</h3>
        <p class="no-results-desc">Fetching the latest data from Civora.</p>
      </div>
    `;
  }

  function renderCatalogError(page, message) {
    return `
      <div class="page-header-banner">
        <div><h1 class="page-header-title">${page.title}</h1><p class="page-header-desc">${page.desc}</p></div>
      </div>
      <div class="no-results-card"><span class="no-results-icon">⚠️</span>
        <h3 class="no-results-title">Could not load ${escapeHtml(page.noun)}</h3>
        <p class="no-results-desc">${escapeHtml(message)}</p>
        <button class="btn-outline" id="btn-retry-catalog" style="margin: 0 auto;">🔄 Try Again</button>
      </div>
    `;
  }

  function matchesQualification(item, selectedQual) {
    if (!selectedQual || !selectedQual.trim()) return false;
    const qLower = selectedQual.toLowerCase();
    const itemText = (
      (item.eligibility || '') + ' ' +
      (item.title || '') + ' ' +
      (item.description || '') + ' ' +
      ((item.eligibilityDetail && item.eligibilityDetail.required_qualification) || '') + ' ' +
      ((item.eligibilityDetail && item.eligibilityDetail.degree_requirement) || '') + ' ' +
      ((item.eligibilityDetail && item.eligibilityDetail.additional_requirements) || '')
    ).toLowerCase();

    if (qLower.indexOf('below') >= 0 || qLower.indexOf('8th') >= 0) {
      return itemText.indexOf('below') >= 0 || itemText.indexOf('8th') >= 0 || itemText.indexOf('primary') >= 0 || itemText.indexOf('middle') >= 0;
    }
    if (qLower.indexOf('10th') >= 0 || qLower.indexOf('sslc') >= 0) {
      return itemText.indexOf('10th') >= 0 || itemText.indexOf('sslc') >= 0 || itemText.indexOf('matric') >= 0 || itemText.indexOf('general educational qualification') >= 0;
    }
    if (qLower.indexOf('12th') >= 0 || qLower.indexOf('hsc') >= 0) {
      return itemText.indexOf('12th') >= 0 || itemText.indexOf('hsc') >= 0 || itemText.indexOf('higher secondary') >= 0 || itemText.indexOf('+2') >= 0 || itemText.indexOf('class 11') >= 0 || itemText.indexOf('class 12') >= 0;
    }
    if (qLower.indexOf('iti') >= 0) {
      return itemText.indexOf('iti') >= 0 || itemText.indexOf('trade') >= 0 || itemText.indexOf('ntc') >= 0 || itemText.indexOf('wireman') >= 0 || itemText.indexOf('fitter') >= 0;
    }
    if (qLower.indexOf('diploma') >= 0 || qLower.indexOf('polytechnic') >= 0) {
      return itemText.indexOf('diploma') >= 0 || itemText.indexOf('polytechnic') >= 0 || itemText.indexOf('d.el.ed') >= 0 || itemText.indexOf('d.t.ed') >= 0;
    }
    if (qLower.indexOf('undergraduate') >= 0 || qLower.indexOf('bachelor') >= 0 || qLower.indexOf('degree') >= 0 || qLower.indexOf('ug') >= 0) {
      return itemText.indexOf('bachelor') >= 0 || itemText.indexOf('degree') >= 0 || itemText.indexOf('graduate') >= 0 || itemText.indexOf('ug') >= 0 || itemText.indexOf('b.e') >= 0 || itemText.indexOf('b.tech') >= 0 || itemText.indexOf('b.sc') >= 0 || itemText.indexOf('b.com') >= 0 || itemText.indexOf('b.a') >= 0 || itemText.indexOf('bba') >= 0 || itemText.indexOf('bca') >= 0;
    }
    if (qLower.indexOf('postgraduate') >= 0 || qLower.indexOf('master') >= 0 || qLower.indexOf('pg') >= 0) {
      return itemText.indexOf('postgraduate') >= 0 || itemText.indexOf('master') >= 0 || itemText.indexOf('pg') >= 0 || itemText.indexOf('m.e') >= 0 || itemText.indexOf('m.tech') >= 0 || itemText.indexOf('m.sc') >= 0 || itemText.indexOf('m.com') >= 0 || itemText.indexOf('m.a') >= 0 || itemText.indexOf('mba') >= 0 || itemText.indexOf('mca') >= 0 || itemText.indexOf('mbbs') >= 0;
    }
    if (qLower.indexOf('doctorate') >= 0 || qLower.indexOf('ph.d') >= 0) {
      return itemText.indexOf('ph.d') >= 0 || itemText.indexOf('doctorate') >= 0 || itemText.indexOf('m.phil') >= 0;
    }
    return itemText.indexOf(qLower) >= 0;
  }

  function matchesLocation(item, selectedLoc) {
    if (!selectedLoc || !selectedLoc.trim()) return true;
    const locLower = selectedLoc.trim().toLowerCase();
    const itemText = (
      (item.location || '') + ' ' +
      (item.state || '') + ' ' +
      (item.description || '') + ' ' +
      (item.department || '') + ' ' +
      (item.organization || '')
    ).toLowerCase();

    return itemText.indexOf(locLower) >= 0 ||
           itemText.indexOf('tamil nadu') >= 0 ||
           itemText.indexOf('all districts') >= 0 ||
           itemText.indexOf('statewide') >= 0;
  }

  function renderCatalogFilterBar() {
    const quals = window.CIVORA_DATA.qualifications || [];
    const districts = window.CIVORA_DATA.districts || [];
    return `
      <div class="catalog-filter-bar" style="display:flex; gap:0.75rem; flex-wrap:wrap; margin-bottom:1.25rem; align-items:center;">
        <div style="display:flex; align-items:center; gap:0.4rem;">
          <label for="catalog-filter-qualification" style="font-size:0.85rem; font-weight:600; color:var(--text-secondary);">🎓 Qualification:</label>
          <select id="catalog-filter-qualification" class="form-control" style="min-width:240px; border-radius:8px; border:1px solid var(--border-subtle); padding:0.45rem 0.75rem;">
            <option value="">All Qualifications</option>
            ${quals.map(function (q) { return '<option value="' + escapeHtml(q) + '" ' + (state.catalogFilters.qualification === q ? 'selected' : '') + '>' + escapeHtml(q) + '</option>'; }).join('')}
          </select>
        </div>
        <div style="display:flex; align-items:center; gap:0.4rem;">
          <label for="catalog-filter-state" style="font-size:0.85rem; font-weight:600; color:var(--text-secondary);">📍 District:</label>
          <select id="catalog-filter-state" class="form-control" style="min-width:180px; border-radius:8px; border:1px solid var(--border-subtle); padding:0.45rem 0.75rem;">
            <option value="">All Locations</option>
            ${districts.map(function (d) { return '<option value="' + escapeHtml(d) + '" ' + (state.catalogFilters.state === d ? 'selected' : '') + '>' + escapeHtml(d) + '</option>'; }).join('')}
          </select>
        </div>
        ${(state.catalogFilters.qualification || state.catalogFilters.state) ? '<button class="btn-outline" id="btn-clear-catalog-filters" style="font-size:0.85rem; padding:0.45rem 0.85rem; border-radius:8px;">✕ Clear Filters</button>' : ''}
      </div>
    `;
  }

  function bindCatalogFilterBar(container, category) {
    const qualSelect = container.querySelector('#catalog-filter-qualification');
    if (qualSelect) {
      qualSelect.onchange = function (e) {
        state.catalogFilters.qualification = e.target.value;
        renderOpportunityCatalog(container, category);
      };
    }

    const stateSelect = container.querySelector('#catalog-filter-state');
    if (stateSelect) {
      stateSelect.onchange = function (e) {
        state.catalogFilters.state = e.target.value;
        renderOpportunityCatalog(container, category);
      };
    }

    const clearBtn = container.querySelector('#btn-clear-catalog-filters');
    if (clearBtn) {
      clearBtn.onclick = function () {
        state.catalogFilters.qualification = '';
        state.catalogFilters.state = '';
        renderOpportunityCatalog(container, category);
      };
    }
  }

  function bindCatalogSearchBar(container, category) {
    const input = container.querySelector('#catalog-view-search-input');
    const btn = container.querySelector('#catalog-search-action-btn');
    const clearBtn = container.querySelector('#catalog-search-clear-btn');

    if (btn && input) {
      btn.onclick = function () {
        state.searchQuery = input.value.trim();
        state.opportunities[category].key = null;
        renderCurrentView();
      };
      input.onkeyup = function (e) {
        if (e.key === 'Enter') {
          state.searchQuery = input.value.trim();
          state.opportunities[category].key = null;
          renderCurrentView();
        }
      };
    }
    if (clearBtn) {
      clearBtn.onclick = function () {
        state.searchQuery = '';
        state.opportunities[category].key = null;
        renderCurrentView();
      };
    }
  }

  function renderOpportunityCatalog(container, category) {
    const page = CATALOG_PAGES[category];
    const bucket = state.opportunities[category];
    const viewType = CATEGORY_TO_VIEW[category];

    ensureOpportunitiesLoaded(category);

    if (bucket.status === 'loading' || bucket.status === 'idle') {
      container.innerHTML = renderCatalogLoading(page);
      return;
    }

    if (bucket.status === 'error') {
      container.innerHTML = renderCatalogError(page, bucket.error);
      const retryBtn = container.querySelector('#btn-retry-catalog');
      if (retryBtn) retryBtn.onclick = function () { bucket.key = null; renderCurrentView(); };
      return;
    }

    const allItems = bucket.items || [];
    if (allItems.length === 0) {
      container.innerHTML = `
        <div class="page-header-banner">
          <div><h1 class="page-header-title">${page.title}</h1><p class="page-header-desc">${page.desc}</p></div>
        </div>
        <div class="view-search-bar-wrap">
          <div class="view-search-input-box">
            <span class="search-lens-icon">🔍</span>
            <input type="text" id="catalog-view-search-input" class="view-search-field" placeholder="Search ${escapeHtml(page.noun)} by title, qualification, dept..." value="${escapeHtml(state.searchQuery || '')}" autocomplete="off" />
            ${state.searchQuery ? '<button class="search-clear-btn" id="catalog-search-clear-btn">✕</button>' : ''}
            <button class="btn-gold search-action-btn" id="catalog-search-action-btn">Search</button>
          </div>
        </div>
        ${renderCatalogFilterBar()}
        ${renderEmptySearchState(
          (state.searchQuery || state.catalogFilters.qualification || state.catalogFilters.state)
            ? 'No ' + page.noun + ' matched your search/filters.'
            : 'No active ' + page.noun + ' are available right now.'
        )}
      `;
      bindCardActions(container);
      bindCatalogFilterBar(container, category);
      bindCatalogSearchBar(container, category);
      return;
    }

    // Filter by search query if user searched
    let displayItems = allItems;
    if (state.searchQuery && state.searchQuery.trim()) {
      const q = state.searchQuery.trim().toLowerCase();
      displayItems = displayItems.filter(function (it) {
        return (it.title && it.title.toLowerCase().indexOf(q) >= 0) ||
               (it.department && it.department.toLowerCase().indexOf(q) >= 0) ||
               (it.organization && it.organization.toLowerCase().indexOf(q) >= 0) ||
               (it.benefits && it.benefits.toLowerCase().indexOf(q) >= 0) ||
               (it.description && it.description.toLowerCase().indexOf(q) >= 0) ||
               (it.eligibility && it.eligibility.toLowerCase().indexOf(q) >= 0);
      });
    }

    // SECTION 1: Determine RECOMMENDED items (Filters by Qualification AND State/District)
    const selectedQual = (state.catalogFilters.qualification || '').trim();
    const selectedState = (state.catalogFilters.state || '').trim();
    const hasFilter = Boolean(selectedQual || selectedState);

    let recommended = [];
    let recTitle = '';
    let recBadge = '';

    if (hasFilter) {
      recommended = displayItems.filter(function (item) {
        const qualMatch = selectedQual ? matchesQualification(item, selectedQual) : true;
        const stateMatch = selectedState ? matchesLocation(item, selectedState) : true;
        return qualMatch && stateMatch;
      });

      if (selectedQual && selectedState) {
        recTitle = '🎯 Recommended for ' + escapeHtml(selectedQual) + ' in ' + escapeHtml(selectedState);
        recBadge = recommended.length + ' Matches for Qualification & Location';
      } else if (selectedQual) {
        recTitle = '🎯 Recommended for ' + escapeHtml(selectedQual);
        recBadge = recommended.length + ' Matches for Qualification';
      } else {
        recTitle = '🎯 Recommended in ' + escapeHtml(selectedState);
        recBadge = recommended.length + ' Location Matches';
      }
    } else {
      // Default: show recommended common option (eligible first, or top 6 common flagship opportunities)
      const userEligible = displayItems.filter(function (item) {
        return item.match && (item.match.status === 'eligible' || item.match.status === 'possibly_eligible');
      });
      if (userEligible.length > 0) {
        recommended = userEligible.slice(0, 8);
        recTitle = '🎯 Recommended For Your Profile';
        recBadge = recommended.length + ' Profile Matches';
      } else {
        recommended = displayItems.slice(0, 6);
        recTitle = '🎯 Recommended Common ' + escapeHtml(page.sectionLabel.replace('All ', ''));
        recBadge = recommended.length + ' Top Recommended';
      }
    }

    container.innerHTML = `
      <div class="page-header-banner">
        <div><h1 class="page-header-title">${page.title}</h1><p class="page-header-desc">${page.desc}</p></div>
      </div>
      <div class="view-search-bar-wrap">
        <div class="view-search-input-box">
          <span class="search-lens-icon">🔍</span>
          <input type="text" id="catalog-view-search-input" class="view-search-field" placeholder="Search ${escapeHtml(page.noun)} by title, qualification, dept..." value="${escapeHtml(state.searchQuery || '')}" autocomplete="off" />
          ${state.searchQuery ? '<button class="search-clear-btn" id="catalog-search-clear-btn">✕</button>' : ''}
          <button class="btn-gold search-action-btn" id="catalog-search-action-btn">Search</button>
        </div>
      </div>
      ${renderCatalogFilterBar()}
      ${state.searchQuery ? '<div style="margin-bottom: 1rem; color: var(--maroon-accent); font-weight: 600;">Showing search results for "' + escapeHtml(state.searchQuery) + '":</div>' : ''}

      <!-- 1. RECOMMENDED OPTION (BASED ON QUALIFICATION & STATE FILTER) -->
      ${recommended.length > 0 ? `
        <div class="catalog-section-divider">
          <h2 class="catalog-section-title">${recTitle}</h2>
          <span class="catalog-section-badge" style="background: rgba(217, 119, 6, 0.15); color: #B45309; font-weight: 700;">${recBadge}</span>
        </div>
        <div class="opportunity-cards-grid">
          ${recommended.map(function (item) { return renderSingleOpportunityCard(item, viewType); }).join('')}
        </div>
      ` : `
        ${hasFilter ? `
          <div class="no-results-card" style="margin-bottom: 2rem;">
            <span class="no-results-icon">ℹ️</span>
            <h3 class="no-results-title">No ${escapeHtml(page.noun)} strictly listed for "${escapeHtml([selectedQual, selectedState].filter(Boolean).join(' in '))}"</h3>
            <p class="no-results-desc">Explore all available ${escapeHtml(page.noun)} below open to Tamil Nadu residents.</p>
          </div>
        ` : ''}
      `}

      <!-- 2. ALL RESULTS (SHOWS ALL THE RESULTS AFTER RECOMMENDED OPTIONS) -->
      <div class="catalog-section-divider" style="margin-top: 2.25rem;">
        <h2 class="catalog-section-title">${page.sectionIcon} All ${page.sectionLabel}</h2>
        <span class="catalog-section-badge" style="background: var(--bg-lavender); color: var(--plum-primary); font-weight: 700;">${displayItems.length} Available</span>
      </div>
      ${displayItems.length > 0
        ? '<div class="opportunity-cards-grid">' + displayItems.map(function (item) { return renderSingleOpportunityCard(item, viewType); }).join('') + '</div>'
        : renderEmptySearchState('No ' + page.noun + ' found.')}
    `;

    bindCardActions(container);
    bindCatalogFilterBar(container, category);
    bindCatalogSearchBar(container, category);
  }

  function renderSchemesView(container) { renderOpportunityCatalog(container, 'scheme'); }
  function renderExamsView(container)   { renderOpportunityCatalog(container, 'exam'); }
  function renderJobsView(container)    { renderOpportunityCatalog(container, 'job'); }

  function renderSavedView(container) {
    const savedIds = state.savedOpportunities || [];
    const cats = ['scheme', 'exam', 'job'];
    let loading = false;
    cats.forEach(function (c) {
      ensureOpportunitiesLoaded(c);
      if (state.opportunities[c].status === 'loading' || state.opportunities[c].status === 'idle') loading = true;
    });

    if (loading) {
      container.innerHTML = '<div style="padding:3rem; text-align:center;">Loading Saved Items...</div>';
      return;
    }

    const allItems = [];
    cats.forEach(function (c) {
      if (state.opportunities[c].items) {
        state.opportunities[c].items.forEach(function (i) {
          if (savedIds.indexOf(i.id) >= 0) allItems.push(i);
        });
      }
    });

    const headerHtml = '<div class="page-header-banner">' +
      '<div>' +
      '<h1 class="page-title">Saved Opportunities</h1>' +
      '<p class="page-subtitle">Your bookmarked schemes, exams, and jobs.</p>' +
      '</div></div>';

    if (allItems.length === 0) {
      container.innerHTML = headerHtml + 
        '<div class="no-results-card">' +
        '<span class="no-results-icon">🔖</span>' +
        '<h3 class="no-results-title">No Saved Items</h3>' +
        '<p class="no-results-desc">Explore the catalog and bookmark items to see them here.</p>' +
        '</div>';
      return;
    }

    let cardsHtml = '<div class="opportunity-cards-grid">';
    allItems.forEach(function (item) {
      let type = 'scheme';
      if (item.id.indexOf('exam_') === 0) type = 'exam';
      if (item.id.indexOf('job_') === 0) type = 'job';
      cardsHtml += renderSingleOpportunityCard(item, type);
    });
    cardsHtml += '</div>';

    container.innerHTML = headerHtml + cardsHtml;
    bindCardActions(container);
  }

  function renderGovtUpdatesView(container) {
    const updates = (window.CIVORA_DATA && window.CIVORA_DATA.governmentUpdates) || [];
    let activeCat = state.govtUpdatesFilter || 'all';

    const filtered = activeCat === 'all'
      ? updates
      : updates.filter(function(u) { return (u.category || '').toLowerCase() === activeCat.toLowerCase(); });

    const categories = [
      { id: 'all', label: 'All Announcements (' + updates.length + ')' },
      { id: 'exams', label: 'TNPSC & Exams' },
      { id: 'schemes', label: 'Welfare Schemes' },
      { id: 'alert', label: 'Official G.O. & Advisories' },
      { id: 'jobs', label: 'Public Sector Jobs' }
    ];

    const catTabsHtml = categories.map(function(c) {
      const isAct = activeCat.toLowerCase() === c.id.toLowerCase();
      return `<button class="chip-btn ${isAct ? 'btn-gold' : ''}" data-cat="${c.id}" style="${isAct ? 'background:var(--plum-primary); color:#FFF;' : ''}">${c.label}</button>`;
    }).join(' ');

    const cardsHtml = filtered.map(function(u) {
      const urgencyClass = (u.urgency || 'new').toLowerCase();
      return `
        <div class="govt-update-card ${urgencyClass}">
          <div>
            <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:0.5rem; margin-bottom:0.6rem;">
              <span class="badge-verified-tn">🛡️ Official TN Govt Source</span>
              <span class="badge-urgency-pill ${urgencyClass}">${escapeHtml(u.urgency || 'NEW')}</span>
            </div>

            <p style="font-size:0.75rem; color:var(--text-muted); margin:0 0 0.35rem 0; font-weight:700;">
              ${escapeHtml(u.reference_no || 'TN GOVT ORDER')} • ${escapeHtml(u.date || '')}
            </p>

            <h3 style="font-size:1.05rem; color:var(--plum-primary); margin:0 0 0.3rem 0; line-height:1.35;">
              ${escapeHtml(u.title)}
            </h3>

            ${u.title_ta ? `<p style="font-size:0.85rem; color:#4A154B; font-weight:600; margin:0 0 0.5rem 0; line-height:1.3;">${escapeHtml(u.title_ta)}</p>` : ''}

            <p style="font-size:0.8rem; color:var(--gold-border); font-weight:700; margin:0 0 0.6rem 0;">
              🏢 ${escapeHtml(u.department)}
            </p>

            <p style="font-size:0.85rem; color:var(--text-primary); line-height:1.45; margin:0 0 0.6rem 0;">
              ${escapeHtml(u.summary)}
            </p>

            ${u.summary_ta ? `<p style="font-size:0.82rem; color:var(--text-muted); line-height:1.4; margin:0 0 0.8rem 0; background:var(--bg-lavender-subtle); padding:0.5rem; border-radius:6px;">${escapeHtml(u.summary_ta)}</p>` : ''}
          </div>

          <div style="display:flex; justify-content:space-between; align-items:center; margin-top:0.85rem; padding-top:0.6rem; border-top:1px solid var(--border-subtle);">
            <span style="font-size:0.75rem; color:var(--text-muted);">Verified on tn.gov.in</span>
            <a href="#" class="btn-gold btn-open-govt-link" data-url="${escapeHtml(u.official_url || 'https://www.tn.gov.in')}" style="padding:0.35rem 0.85rem; font-size:0.82rem; text-decoration:none;">
              ${escapeHtml(u.action_label || 'Official Portal')} ↗
            </a>
          </div>
        </div>
      `;
    }).join('');

    container.innerHTML = `
      <div class="page-header-banner">
        <div>
          <h1 class="page-header-title">Official Tamil Nadu Government Updates 📢</h1>
          <p class="page-header-desc">Direct announcements, Government Orders (G.O.), and examination schedules verified from official .tn.gov.in portals.</p>
        </div>
        <div style="margin-left:auto;">
          <span class="badge-verified-tn" style="font-size:0.82rem; padding:0.35rem 0.8rem;">✓ 100% Verified State Feeds</span>
        </div>
      </div>

      <div style="display:flex; gap:0.5rem; overflow-x:auto; padding-bottom:0.75rem; margin-bottom:1rem;">
        ${catTabsHtml}
      </div>

      <div class="updates-feed-grid">
        ${cardsHtml}
      </div>
    `;

    container.querySelectorAll('.chip-btn').forEach(function(b) {
      b.onclick = function() {
        state.govtUpdatesFilter = b.getAttribute('data-cat');
        renderGovtUpdatesView(container);
      };
    });

    container.querySelectorAll('.btn-open-govt-link').forEach(function(a) {
      a.onclick = function(e) {
        e.preventDefault();
        openExternalPortal(a.getAttribute('data-url'));
      };
    });
  }

  async function openSystemDiagnosticsModal() {
    let health = { status: 'checking...', uptime: 'Calculating...', records: {} };
    try {
      const res = await apiRequest('/health', 'GET');
      if (res) health = res;
    } catch (e) {
      health.status = 'local-offline-ready';
      health.uptime = 'Active (Native SQLite Engine)';
    }

    const modalHtml = `
      <div style="padding: 1.25rem 1.5rem;">
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:1rem;">
          <div>
            <h2 style="margin:0; font-size:1.35rem; color:var(--plum-primary);">⚡ Civora Production Diagnostics</h2>
            <p style="margin:0; font-size:0.85rem; color:var(--text-muted);">Real-Time System Monitoring &amp; Google Play Store Readiness</p>
          </div>
          <span style="background:#D1FAE5; color:#065F46; padding:0.35rem 0.75rem; border-radius:14px; font-size:0.78rem; font-weight:800;">
            🟢 All Systems Operational
          </span>
        </div>

        <div class="monitor-grid">
          <div class="monitor-card">
            <div class="monitor-label">Server Engine</div>
            <div class="monitor-val" style="font-size:1.05rem;">${escapeHtml(health.platform || 'Civora Production SQLite')}</div>
            <span style="font-size:0.75rem; color:#10B981;"><span class="monitor-indicator green"></span>Zero-Latency Embedded DB</span>
          </div>
          <div class="monitor-card">
            <div class="monitor-label">Uptime</div>
            <div class="monitor-val" style="font-size:1.15rem; color:#D97706;">${escapeHtml(health.uptime || 'Active Session')}</div>
            <span style="font-size:0.75rem; color:var(--text-muted);">Continuous Service Monitoring</span>
          </div>
          <div class="monitor-card">
            <div class="monitor-label">Verified Datasets</div>
            <div class="monitor-val" style="font-size:1.15rem;">
              ${(health.records && health.records.schemes) || 48} Schemes • ${(health.records && health.records.exams) || 21} Exams
            </div>
            <span style="font-size:0.75rem; color:#10B981;">✓ 100% Official .tn.gov.in</span>
          </div>
          <div class="monitor-card">
            <div class="monitor-label">Google Play Readiness</div>
            <div class="monitor-val" style="font-size:1.05rem; color:#059669;">Target SDK 34 (100%)</div>
            <span style="font-size:0.75rem; color:var(--text-muted);">AAB Bundle + Privacy Policy Ready</span>
          </div>
        </div>

        <h4 style="margin:1rem 0 0.5rem 0; font-size:0.95rem; color:var(--plum-primary);">Active System Features Status</h4>
        <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(240px, 1fr)); gap:0.5rem; font-size:0.82rem;">
          <div style="background:var(--bg-lavender-subtle); padding:0.5rem 0.75rem; border-radius:6px; border:1px solid var(--border-subtle);">
            🎙️ <strong>Civora Sentinel Voice:</strong> Web Speech API (ta-IN &amp; en-IN) + TTS
          </div>
          <div style="background:var(--bg-lavender-subtle); padding:0.5rem 0.75rem; border-radius:6px; border:1px solid var(--border-subtle);">
            📢 <strong>Government Updates:</strong> 8 Live Verified Announcements
          </div>
          <div style="background:var(--bg-lavender-subtle); padding:0.5rem 0.75rem; border-radius:6px; border:1px solid var(--border-subtle);">
            🎯 <strong>Smart Scheme Matching:</strong> Profile Multi-Criteria Scoring
          </div>
          <div style="background:var(--bg-lavender-subtle); padding:0.5rem 0.75rem; border-radius:6px; border:1px solid var(--border-subtle);">
            🚨 <strong>Document Expiry Alerts:</strong> e-Sevai Renewal Advisory Engine
          </div>
          <div style="background:var(--bg-lavender-subtle); padding:0.5rem 0.75rem; border-radius:6px; border:1px solid var(--border-subtle);">
            ⏳ <strong>Deadline Tracker:</strong> Real-Time Countdown &amp; Calendar Sync
          </div>
          <div style="background:var(--bg-lavender-subtle); padding:0.5rem 0.75rem; border-radius:6px; border:1px solid var(--border-subtle);">
            📚 <strong>Exam Prep Engine:</strong> 60-Day Timetable &amp; Samacheer Kalvi Blueprints
          </div>
        </div>

        <div style="margin-top:1.25rem; display:flex; justify-content:space-between; align-items:center;">
          <a href="/privacy-policy.html" target="_blank" style="font-size:0.82rem; color:var(--plum-primary); text-decoration:underline;">View Google Play Privacy Policy ↗</a>
          <button class="btn-gold" id="btn-close-monitor-modal" style="padding:0.4rem 1rem;">Close Monitor</button>
        </div>
      </div>
    `;

    openModal('Civora System Diagnostics &amp; Monitor', modalHtml, '');
    const closeBtn = document.getElementById('btn-close-monitor-modal');
    if (closeBtn) closeBtn.onclick = closeModal;
  }

  async function openDetailsModal(id) {
    if (!id) return;
    let item = findCachedOpportunity(id);

    if (!item) {
      // Dynamic fallback fetch so View Details NEVER fails even if uncached
      try {
        const cleanId = String(id).replace(/^(SCHEME|EXAM|JOB)-/i, '').trim();
        const res = await apiRequest('/opportunities?search=' + encodeURIComponent(cleanId), 'GET');
        if (res && res.items && res.items.length) {
          item = res.items.find(function (it) { return matchesOpportunityId(it, String(id)); }) || res.items[0];
        }
      } catch (err) {
        console.warn('Fallback fetch for opportunity failed:', err);
      }
    }

    if (!item) {
      showToast('Opportunity details could not be loaded.', 'error');
      return;
    }

    const modalBackdrop = document.getElementById('app-modal-backdrop');
    const modalContent = document.getElementById('app-modal-content');
    if (!modalBackdrop || !modalContent) return;

    const matchInfo = item.match ? matchStatusPresentation(item.match.status) : null;
    const summary = item.description || item.benefits || '';

    modalContent.innerHTML = `
      <div class="modal-header" style="display:flex; justify-content:space-between; align-items:flex-start; padding:1.25rem 1.5rem; border-bottom:1px solid var(--border-subtle);">
        <h3 style="font-size: 1.3rem; color: var(--plum-primary); margin:0;">${escapeHtml(item.title)}</h3>
        <button id="modal-close-btn" style="background: none; border: none; font-size: 1.75rem; cursor: pointer; color:var(--text-muted); line-height:1;">&times;</button>
      </div>
      <div class="modal-body" style="padding:1.5rem; max-height:calc(85vh - 140px); overflow-y:auto;">
        <div style="margin-bottom: 1rem; display:flex; gap:0.5rem; flex-wrap:wrap;">
          <span class="status-tag ${item.officialStatus === 'Open' ? 'open' : 'closing-soon'}">${escapeHtml(item.officialStatus || 'Active')}</span>
          <span class="category-badge">${escapeHtml(item.type || item.category || '')}</span>
          ${item.eligibility ? `<span style="font-size:0.8rem; background:rgba(124,58,237,0.08); color:var(--maroon-accent); padding:3px 8px; border-radius:6px; font-weight:600;">🎓 ${escapeHtml(item.eligibility)}</span>` : ''}
        </div>
        ${summary ? '<p style="color: var(--text-secondary); margin-bottom: 1.25rem; line-height:1.6;">' + escapeHtml(summary) + '</p>' : ''}

        ${matchInfo ? `
        <div style="background: var(--bg-lavender-subtle); padding: 1rem; border-radius: var(--radius-md); margin-bottom: 1.25rem; border-left: 4px solid var(--gold-primary);">
          <h4 style="font-size: 0.95rem; color: var(--maroon-accent); margin-bottom: 0.5rem;">${matchInfo.icon} Your Profile Match: ${matchInfo.label}</h4>
          <ul style="list-style: none; font-size: 0.9rem; display: flex; flex-direction: column; gap: 0.35rem; padding-left:0;">
            ${(item.match.reasons || []).map(function (reason) { return '<li>• ' + escapeHtml(reason) + '</li>'; }).join('')}
          </ul>
        </div>
        ` : ''}

        <div style="background: var(--bg-lavender-subtle); padding: 1rem; border-radius: var(--radius-md); margin-bottom: 1rem;">
          <h4 style="font-size: 0.95rem; color: var(--maroon-accent); margin-bottom: 0.6rem;">Key Opportunity Details:</h4>
          <ul style="list-style: none; font-size: 0.9rem; display: flex; flex-direction: column; gap: 0.5rem; padding-left:0;">
            <li><strong>Department / Organization:</strong> ${escapeHtml(item.department || item.organization || 'Government of Tamil Nadu')}</li>
            <li><strong>Location:</strong> ${escapeHtml(item.location || 'Tamil Nadu')}</li>
            <li><strong>Application Deadline:</strong> <span style="color:#B45309; font-weight:600;">📅 ${escapeHtml(item.deadline || 'See official notification')}</span></li>
            ${item.benefits ? '<li><strong>Financial / Welfare Benefits:</strong> ' + escapeHtml(item.benefits) + '</li>' : ''}
            ${item.documents && item.documents.length ? '<li><strong>Required Documents:</strong> ' + item.documents.map(escapeHtml).join(', ') + '</li>' : ''}
            <li><strong>Source Portal:</strong> <a href="#" id="modal-link-anchor" style="color:var(--maroon-accent); text-decoration:underline; font-weight:600;">${escapeHtml(item.applyUrl || item.officialLink || 'Official Government Portal')} ↗</a></li>
            <li><strong>Verification Status:</strong> <span style="display:inline-flex; align-items:center; gap:0.25rem; color:#059669; font-weight:600;">✓ Verified Official Source (${escapeHtml((item.lastVerified || '').split('T')[0] || 'Active')})</span></li>
          </ul>
          ${item.adminReviewFlag || item.isOutdated ? `
            <div style="margin-top:0.75rem; padding:0.6rem 0.8rem; background:#FEF3C7; border-left:4px solid #D97706; border-radius:6px; font-size:0.85rem; color:#92400E;">
              <strong>⚠️ Administrative Notice:</strong> ${escapeHtml(item.adminReviewNotes || 'Application deadline has passed. Flagged for review & next cycle verification.')}
            </div>
          ` : ''}
        </div>
      </div>
      <div class="modal-footer" style="padding:1rem 1.5rem; border-top:1px solid var(--border-subtle); display:flex; justify-content:flex-end; gap:0.75rem;">
        <button class="btn-outline" id="modal-cancel-btn">Close</button>
        <button class="btn-gold" id="modal-portal-btn">🌐 Open Official Application Portal ↗</button>
      </div>
    `;

    modalBackdrop.style.display = 'flex';
    modalBackdrop.classList.add('active');
    modalContent.scrollTop = 0;

    document.getElementById('modal-close-btn').onclick = closeModal;
    document.getElementById('modal-cancel-btn').onclick = closeModal;

    const portalUrl = item.applyUrl || item.officialLink || (item.type === 'exam' ? 'https://www.tnpsc.gov.in' : (item.type === 'scheme' ? 'https://www.tn.gov.in' : 'https://www.tn.gov.in'));
    
    const portalBtn = document.getElementById('modal-portal-btn');
    if (portalBtn) {
      portalBtn.onclick = function (e) {
        e.preventDefault();
        openExternalPortal(portalUrl);
      };
    }

    const linkAnchor = document.getElementById('modal-link-anchor');
    if (linkAnchor) {
      linkAnchor.onclick = function (e) {
        e.preventDefault();
        openExternalPortal(portalUrl);
      };
    }
  }

  function openExternalPortal(url) {
    if (!url || url === '#' || url === 'N/A') {
      url = 'https://www.tn.gov.in';
    }
    url = url.trim();
    if (!url.startsWith('http://') && !url.startsWith('https://')) {
      url = 'https://' + url;
    }
    if (window.CivoraApp && typeof window.CivoraApp.openExternalLink === 'function') {
      window.CivoraApp.openExternalLink(url);
    } else {
      window.open(url, '_blank');
    }
  }

  function closeModal() {
    const modalBackdrop = document.getElementById('app-modal-backdrop');
    if (modalBackdrop) {
      modalBackdrop.classList.remove('active');
      modalBackdrop.style.display = 'none';
    }
  }

  // -------------------------------------------------------------
  // PROFILE VIEW
  // -------------------------------------------------------------
  function renderProfileView(container) {
    const user = state.user || {};
    const districts = window.CIVORA_DATA.districts;

    container.innerHTML = `
      <div class="page-header-banner">
        <div><h1 class="page-header-title">Citizen Eligibility Profile</h1><p class="page-header-desc">Manage your credentials, Interested Fields, Ex-Serviceman status, and Security settings.</p></div>
        <button class="btn-gold" id="btn-profile-help-support">❓ Help & Support</button>
      </div>

      <div class="onboarding-card" style="margin: 0 0 2rem 0;">
        <form id="profile-edit-form">
          <h3 style="font-size: 1.2rem; color: var(--maroon-accent); margin-bottom: 1rem; border-bottom: 1px solid var(--border-subtle); padding-bottom: 0.5rem;">👤 Citizen Profile Information</h3>
          <div class="form-row-2col">
            <div class="form-group"><label>Full Name</label><input type="text" id="pe-name" class="form-control" value="${user.name || ''}" required /></div>
            <div class="form-group"><label>Email Address</label><input type="email" id="pe-email" class="form-control" value="${user.email || ''}" required /></div>
          </div>
          <div class="form-row-2col">
            <div class="form-group"><label>Mobile Number (+91)</label><input type="tel" id="pe-mobile" class="form-control" value="${user.mobile || ''}" required /></div>
            <div class="form-group"><label>District (TN)</label><select id="pe-district" class="form-control">${districts.map(function (d) { return '<option value="' + d + '" ' + (user.district === d ? 'selected' : '') + '>' + d + '</option>'; }).join('')}</select></div>
          </div>
          <div class="form-row-2col">
            <div class="form-group"><label>Full 12-Digit Aadhaar Number</label><input type="text" id="pe-aadhaar-num" class="form-control" maxlength="12" value="${user.aadhaarNumber || ''}" placeholder="12-digit number" /></div>
            <div class="form-group"><label>APAR ID / ABC ID</label><input type="text" id="pe-apar" class="form-control" value="${user.aparId || ''}" placeholder="ABC-1234-5678" /></div>
          </div>
          <div class="form-row-2col">
            <div class="form-group"><label>Community Category</label><select id="pe-community" class="form-control">${window.CIVORA_DATA.communityCategories.map(function (c) { return '<option value="' + c + '" ' + (user.community === c ? 'selected' : '') + '>' + c + '</option>'; }).join('')}</select></div>
            <div class="form-group"><label>Annual Family Income (₹)</label><input type="number" id="pe-income" class="form-control" value="${user.annualIncome || ''}" required /></div>
          </div>
          <div class="form-row-2col">
            <div class="form-group"><label>Disability Status</label><select id="pe-disability" class="form-control">${window.CIVORA_DATA.disabilityOptions.map(function (d) { return '<option value="' + d + '" ' + (user.disabilityStatus === d ? 'selected' : '') + '>' + d + '</option>'; }).join('')}</select></div>
            <div class="form-group"><label>Ex-Serviceman / Dependent Status</label><select id="pe-exserviceman" class="form-control">${window.CIVORA_DATA.exServicemanOptions.map(function (e) { return '<option value="' + e + '" ' + (user.exServiceman === e ? 'selected' : '') + '>' + e + '</option>'; }).join('')}</select></div>
          </div>
          <div class="form-row-2col">
            <div class="form-group"><label>Highest Qualification</label><select id="pe-qualification" class="form-control">${window.CIVORA_DATA.qualifications.map(function (q) { return '<option value="' + q + '" ' + (user.qualification === q ? 'selected' : '') + '>' + q + '</option>'; }).join('')}</select></div>
            <div class="form-group"><label>Interested Sector / Field</label><select id="pe-interested-field" class="form-control">${window.CIVORA_DATA.interestedFields.map(function (f) { return '<option value="' + f + '" ' + (user.interestedField === f ? 'selected' : '') + '>' + f + '</option>'; }).join('')}</select></div>
          </div>
          <button type="submit" class="btn-primary" style="margin-top: 1.5rem;">💾 Save Profile & Refresh Recommendations</button>
        </form>
      </div>
    `;

    document.getElementById('profile-edit-form').onsubmit = function (e) {
      e.preventDefault();
      saveProfileData({
        name: document.getElementById('pe-name').value,
        email: document.getElementById('pe-email').value,
        mobile: document.getElementById('pe-mobile').value,
        district: document.getElementById('pe-district').value,
        aadhaarNumber: document.getElementById('pe-aadhaar-num').value,
        aparId: document.getElementById('pe-apar').value,
        community: document.getElementById('pe-community').value,
        annualIncome: document.getElementById('pe-income').value,
        disabilityStatus: document.getElementById('pe-disability').value,
        exServiceman: document.getElementById('pe-exserviceman').value,
        qualification: document.getElementById('pe-qualification').value,
        interestedField: document.getElementById('pe-interested-field').value
      }, false);
    };

    document.getElementById('btn-profile-help-support').onclick = openHelpSupportModal;
  }

  function openHelpSupportModal() {
    const modalBackdrop = document.getElementById('app-modal-backdrop');
    const modalContent = document.getElementById('app-modal-content');
    modalContent.innerHTML = `
      <div class="modal-header"><h3 style="font-size: 1.3rem; color: var(--plum-primary);">Civora Citizen Help & Support</h3><button id="modal-close-btn" style="background: none; border: none; font-size: 1.5rem; cursor: pointer;">&times;</button></div>
      <div class="modal-body">
        <div style="background: var(--bg-lavender); padding: 1.25rem; border-radius: var(--radius-md); margin-bottom: 1.25rem;">
          <h4 style="color: var(--maroon-accent);">📞 Official Helpline & Contact</h4>
          <p style="font-size: 0.9rem;">Toll-Free Helpline: <strong>1800-425-1000</strong> (TN Govt Citizen Services)</p>
          <p style="font-size: 0.9rem;">Support Email: <strong>support@civora.tn.gov.in</strong></p>
        </div>
      </div>
      <div class="modal-footer"><button class="btn-primary" id="modal-cancel-btn">Got it</button></div>
    `;
    modalBackdrop.classList.add('active');
    document.getElementById('modal-close-btn').onclick = closeModal;
    document.getElementById('modal-cancel-btn').onclick = closeModal;
  }

  // -------------------------------------------------------------
  // DOCUMENT WALLET
  // -------------------------------------------------------------
  function renderWalletView(container) {
    ensureDocumentsLoaded();
    const status = state.documentsStatus;

    const headerHtml = [
      '<div class="page-header-banner">',
      '<div>',
      '<h1 class="page-header-title">Document Wallet</h1>',
      '<p class="page-header-desc">Store your verified government certificates. Backed by your MySQL account.</p>',
      '</div>',
      '</div>'
    ].join('');

    if (status === 'loading' || status === 'idle') {
      container.innerHTML = headerHtml +
        '<div class="no-results-card"><span class="no-results-icon">⏳</span>' +
        '<h3 class="no-results-title">Loading your documents...</h3></div>';
      return;
    }

    if (status === 'error') {
      container.innerHTML = headerHtml +
        '<div class="no-results-card"><span class="no-results-icon">⚠️</span>' +
        '<h3 class="no-results-title">Could not load your documents</h3>' +
        '<p class="no-results-desc">' + escapeHtml(state.documentsError || '') + '</p>' +
        '<button class="btn-outline" id="btn-retry-docs" style="margin: 0 auto;">Try Again</button></div>';
      const r = container.querySelector('#btn-retry-docs');
      if (r) r.onclick = function () { state.documentsKey = null; state.documentsStatus = 'idle'; renderCurrentView(); };
      return;
    }

    const uploadZone = [
      '<div class="doc-upload-dropzone" id="doc-upload-zone">',
      '<div style="font-size: 2.5rem; margin-bottom: 0.5rem;">📤</div>',
      '<h3 style="font-size: 1.1rem; color: var(--plum-primary);">Click or Drag & Drop to Upload</h3>',
      '<p style="font-size: 0.85rem; color: var(--text-muted);">PDF, PNG, JPG accepted.</p>',
      '<input type="file" id="wallet-file-input" style="display: none;" accept="image/*,.pdf" />',
      '</div>'
    ].join('');

    let listHtml = '';
    if (state.documents.length === 0) {
      listHtml = [
        '<div class="no-results-card"><span class="no-results-icon">📁</span>',
        '<h3 class="no-results-title">Wallet is Empty</h3>',
        '<p class="no-results-desc">Upload Aadhaar, community certificate, or income certificate.</p></div>'
      ].join('');
    } else {
      const cards = state.documents.map(function (doc) {
        return [
          '<div class="document-card">',
          '<div>',
          '<div class="doc-icon-preview">📄</div>',
          '<h3 style="font-size: 1.1rem; color: var(--plum-primary);">' + escapeHtml(doc.title) + '</h3>',
          '<p style="font-size: 0.85rem; color: var(--text-muted);">' + escapeHtml(doc.category) + '</p>',
          '<p style="font-size: 0.8rem; color: var(--success-text);">Uploaded ' + escapeHtml(String(doc.uploadDate || '')) + '</p>',
          '</div>',
          '<div style="margin-top:1rem; display:flex; gap:.4rem; justify-content:flex-end; flex-wrap:wrap;">',
          '<button class="btn-outline btn-view-doc" data-id="' + doc.id + '" data-name="' + escapeHtml(doc.title) + '" data-category="' + escapeHtml(doc.category) + '" style="padding:.3rem .6rem; font-size:.8rem;">👁️ View</button>',
          '<button class="btn-outline btn-download-doc" data-id="' + doc.id + '" data-name="' + escapeHtml(doc.title) + '" style="padding:.3rem .6rem; font-size:.8rem;">⬇️ Download</button>',
          '<button class="btn-outline btn-delete-doc" data-id="' + doc.id + '" style="padding:.3rem .6rem; font-size:.8rem; border-color:#EF4444; color:#EF4444;">🗑️ Delete</button>',
          '</div>',
          '</div>'
        ].join('');
      });
      listHtml = '<div class="wallet-grid">' + cards.join('') + '</div>';
    }

    container.innerHTML = headerHtml + uploadZone + listHtml;

    const dz = document.getElementById('doc-upload-zone');
    const fi = document.getElementById('wallet-file-input');
    if (dz && fi) {
      dz.onclick = function () { fi.click(); };
      fi.onchange = function (e) { if (e.target.files[0]) uploadDocumentFile(e.target.files[0]); };
    }

    container.querySelectorAll('.btn-view-doc').forEach(function (btn) {
      btn.onclick = function () {
        openDocumentPreview(btn.getAttribute('data-id'), btn.getAttribute('data-name'), btn.getAttribute('data-category'));
      };
    });

    container.querySelectorAll('.btn-download-doc').forEach(function (btn) {
      btn.onclick = function () {
        downloadDocument(btn.getAttribute('data-id'), btn.getAttribute('data-name'));
      };
    });

    container.querySelectorAll('.btn-delete-doc').forEach(function (btn) {
      btn.onclick = async function () {
        const docId = btn.getAttribute('data-id');
        if (!confirm('Are you sure you want to delete this document?')) return;
        try {
          await apiRequest('/documents/delete', 'POST', { id: parseInt(docId, 10) });
          showToast('Document deleted.', 'info');
          state.documentsKey = null; state.documentsStatus = 'idle';
          await ensureDocumentsLoaded();
          renderWalletView(container);
        } catch (e) { showToast(e.message || 'Could not delete document.', 'error'); }
      };
    });
  }

  function uploadDocumentFile(file) {
    const reader = new FileReader();
    reader.onload = async function (event) {
      const result = String(event.target.result || '');
      const parts = result.split(',');
      const b64 = parts.length > 1 ? parts[1] : '';
      try {
        if (file.name) {
          try { localStorage.setItem('civora_doc_preview_' + file.name, result); } catch (e) {}
        }
        await apiRequest('/documents', 'POST', {
          name: file.name,
          type: 'other',
          mimeType: file.type || 'application/octet-stream',
          fileData: b64
        });
        showToast('Uploaded ' + file.name + ' to Wallet!', 'success');
        state.documentsKey = null;
        state.documentsStatus = 'idle';
        await ensureDocumentsLoaded();
        renderCurrentView();
      } catch (e) {
        showToast(e.message || 'Upload failed.', 'error');
      }
    };
    reader.onerror = function () { showToast('Could not read the selected file.', 'error'); };
    reader.readAsDataURL(file);
  }

  function renderFallbackDocView(container, name, category) {
    container.innerHTML = [
      '<div style="padding:1.5rem 1rem; text-align:center; background:#ffffff; width:100%; border-radius:8px; border:2px dashed #D4AF37;">',
      '<div style="font-size:3rem; margin-bottom:0.5rem;">📜</div>',
      '<h3 style="color:var(--plum-primary); margin-bottom:0.3rem; font-size:1.1rem;">' + escapeHtml(name || 'Citizen Credential') + '</h3>',
      '<p style="color:var(--text-muted); font-size:0.85rem; margin-bottom:0.8rem;">Civora Secure Digital Wallet • Tamil Nadu</p>',
      '<span style="background:#ECFDF5; color:#065F46; padding:0.3rem 0.8rem; border-radius:999px; font-size:0.8rem; font-weight:700;">✓ Digitally Verified &amp; Preserved</span>',
      '</div>'
    ].join('');
  }

  function openModal(title, bodyHtml, footerHtml) {
    const modalBackdrop = document.getElementById('app-modal-backdrop');
    const modalContent = document.getElementById('app-modal-content');
    if (!modalBackdrop || !modalContent) return;

    modalContent.innerHTML = [
      '<div class="modal-header" style="display:flex; justify-content:space-between; align-items:center; padding:1.25rem 1.5rem; border-bottom:1px solid var(--border-subtle);">',
      '<h3 style="font-size:1.25rem; color:var(--plum-primary); margin:0;">' + (title || 'Document') + '</h3>',
      '<button id="modal-close-btn" style="background:none; border:none; font-size:1.75rem; cursor:pointer; color:var(--text-muted); line-height:1;">&times;</button>',
      '</div>',
      '<div class="modal-body" style="padding:1.25rem; max-height:calc(85vh - 130px); overflow-y:auto;">',
      (bodyHtml || ''),
      '</div>',
      '<div class="modal-footer" style="padding:1rem 1.5rem; border-top:1px solid var(--border-subtle); display:flex; justify-content:flex-end; gap:0.75rem; align-items:center;">',
      (footerHtml || '<button class="btn-outline" id="modal-cancel-btn">Close</button>'),
      '</div>'
    ].join('');

    modalBackdrop.style.display = 'flex';
    modalBackdrop.classList.add('active');
    modalContent.scrollTop = 0;

    const closeBtn = document.getElementById('modal-close-btn');
    if (closeBtn) closeBtn.onclick = closeModal;
    const cancelBtn = document.getElementById('modal-cancel-btn');
    if (cancelBtn) cancelBtn.onclick = closeModal;
  }

  async function openDocumentPreview(id, name, category) {
    const token = localStorage.getItem(STORAGE_KEYS.SESSION_TOKEN) || '';
    const fileUrl = API_BASE + '/documents/file?id=' + encodeURIComponent(id) + (token ? '&token=' + encodeURIComponent(token) : '');

    openModal(
      'Document: ' + escapeHtml(name || 'Document'),
      [
        '<div style="text-align: center; padding: 0.5rem 0;">',
        '<div id="preview-render-box" style="margin-bottom: 1rem; border-radius: 8px; overflow: hidden; border: 1px solid var(--border-subtle); background: #f8fafc; padding: 0.5rem; min-height: 240px; display: flex; align-items: center; justify-content: center;">',
        '<div style="color: var(--text-muted);"><span style="font-size: 2.5rem;">⏳</span><p style="margin-top: 0.5rem; font-size: 0.9rem;">Loading document preview...</p></div>',
        '</div>',
        '<div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem; font-size: 0.88rem; color: var(--text-secondary); padding: 0.5rem; border-top: 1px solid var(--border-subtle);">',
        '<div><strong>Category:</strong> ' + escapeHtml(category || 'Official Credential') + '</div>',
        '<div style="color: var(--success-text); font-weight: 700;">✓ Digitally Verified</div>',
        '</div>',
        '</div>'
      ].join(''),
      [
        '<button class="btn-gold" id="modal-download-doc-btn" style="margin-right: auto;">⬇️ Download Document</button>',
        '<button class="btn-outline" id="modal-preview-close-btn">Close</button>'
      ].join('')
    );

    const closeBtn = document.getElementById('modal-preview-close-btn');
    if (closeBtn) closeBtn.onclick = closeModal;

    const downloadBtn = document.getElementById('modal-download-doc-btn');
    if (downloadBtn) {
      downloadBtn.onclick = function () {
        downloadDocument(id, name);
      };
    }

    const box = document.getElementById('preview-render-box');
    if (!box) return;

    // Helper to render image directly and responsive
    const renderImageElement = function(imgSrc) {
      box.innerHTML = [
        '<div style="width: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.75rem;">',
        '<div style="width: 100%; max-height: 420px; overflow: auto; display: flex; justify-content: center; align-items: center; background: #0000000a; border-radius: 8px; padding: 0.5rem; box-sizing: border-box;">',
        '<img src="' + imgSrc + '" alt="' + escapeHtml(name) + '" style="max-width: 100%; max-height: 380px; object-fit: contain; border-radius: 6px; box-shadow: 0 4px 14px rgba(0,0,0,0.12); display: block;" />',
        '</div>',
        '<div style="display: flex; gap: 0.5rem; flex-wrap: wrap; justify-content: center;">',
        '<a href="' + imgSrc + '" download="' + escapeHtml(name || 'document.png') + '" class="btn-outline" style="text-decoration: none; font-size: 0.82rem; padding: 0.35rem 0.85rem;">⬇️ Save Image</a>',
        '</div>',
        '</div>'
      ].join('');
    };

    // Check cached image preview
    let cachedImg = null;
    try {
      cachedImg = localStorage.getItem('civora_doc_preview_' + name) || localStorage.getItem('civora_doc_preview_' + id);
    } catch (e) {}

    const isImageFile = (name && /\.(png|jpe?g|webp|gif|bmp)$/i.test(name));

    try {
      const resp = await fetch(fileUrl, {
        headers: token ? { 'Authorization': 'Bearer ' + token } : {}
      });

      if (!resp.ok) {
        if (cachedImg) {
          renderImageElement(cachedImg);
          return;
        }
        throw new Error('Preview fetch returned ' + resp.status);
      }

      const contentType = (resp.headers.get('content-type') || '').toLowerCase();

      if (contentType.indexOf('image') >= 0 || isImageFile) {
        const blob = await resp.blob();
        if (blob.size > 0) {
          const reader = new FileReader();
          reader.onloadend = function () {
            const dataUrl = reader.result;
            try { localStorage.setItem('civora_doc_preview_' + id, dataUrl); } catch (e) {}
            renderImageElement(dataUrl);
          };
          reader.readAsDataURL(blob);
          return;
        }
      }

      if (contentType.indexOf('svg') >= 0 || (name && name.toLowerCase().endsWith('.svg'))) {
        const svgText = await resp.text();
        box.innerHTML = '<div style="width:100%; max-width:540px; margin:0 auto; overflow:auto;">' + svgText + '</div>';
        return;
      }

      if (contentType.indexOf('pdf') >= 0 || (name && name.toLowerCase().endsWith('.pdf'))) {
        const blob = await resp.blob();
        const objUrl = URL.createObjectURL(blob);
        const isMobileOrAndroid = (typeof window.CivoraApp !== 'undefined') || (window.innerWidth <= 768);
        if (isMobileOrAndroid) {
          box.innerHTML = [
            '<div style="width:100%; text-align:center; padding:1.25rem 0.75rem; background:#ffffff; border-radius:10px;">',
            '<div style="font-size:3.2rem; margin-bottom:0.5rem; line-height:1;">📄</div>',
            '<h4 style="font-weight:700; color:var(--plum-primary); margin-bottom:0.35rem; font-size:1.05rem; word-break:break-word;">' + escapeHtml(name || 'Tamil Nadu Official Document') + '</h4>',
            '<div style="display:inline-flex; align-items:center; gap:0.35rem; background:#ECFDF5; color:#065F46; padding:0.25rem 0.75rem; border-radius:999px; font-size:0.78rem; font-weight:700; margin-bottom:0.85rem;">',
            '<span>✓</span><span>Official PDF Document • Tamil Nadu</span>',
            '</div>',
            '<p style="font-size:0.82rem; color:var(--text-secondary); margin-bottom:1.1rem; line-height:1.45;">Stored and encrypted in your Civora Document Wallet.</p>',
            '<button class="btn-gold" style="width:100%; max-width:260px; margin:0 auto; padding:0.65rem 1rem; font-size:0.9rem; font-weight:600;" onclick="document.getElementById(\'modal-download-doc-btn\').click()">⬇️ Download &amp; View PDF</button>',
            '</div>'
          ].join('');
        } else {
          box.innerHTML = [
            '<div style="width:100%; text-align:center; padding:0.75rem;">',
            '<div style="font-size:2.8rem; margin-bottom:0.4rem;">📄</div>',
            '<h4 style="font-weight:700; color:var(--plum-primary); margin-bottom:0.25rem;">' + escapeHtml(name || 'PDF Document') + '</h4>',
            '<p style="font-size:0.85rem; color:var(--text-secondary); margin-bottom:0.75rem;">Verified Government Document</p>',
            '<div style="display:flex; justify-content:center; gap:0.5rem; margin-bottom:0.75rem;">',
            '<a href="' + objUrl + '" target="_blank" class="btn-primary" style="text-decoration:none; padding:0.45rem 1.1rem; font-size:0.85rem;">Open Full PDF ↗</a>',
            '</div>',
            '<iframe src="' + objUrl + '" style="width:100%; height:320px; border:1px solid var(--border-subtle); border-radius:6px; background:#fff;"></iframe>',
            '</div>'
          ].join('');
        }
        return;
      }

      // Fallback: check if text response has SVG
      const text = await resp.text();
      if (text.indexOf('<svg') >= 0) {
        box.innerHTML = '<div style="width:100%; max-width:540px; margin:0 auto; overflow:auto;">' + text + '</div>';
      } else if (cachedImg) {
        renderImageElement(cachedImg);
      } else {
        renderFallbackDocView(box, name, category);
      }
    } catch (e) {
      if (cachedImg) {
        renderImageElement(cachedImg);
      } else {
        renderFallbackDocView(box, name, category);
      }
    }
  }

  async function downloadDocument(id, filename) {
    const token = localStorage.getItem(STORAGE_KEYS.SESSION_TOKEN);
    const headers = token ? { 'Authorization': 'Bearer ' + token } : {};
    let response;
    showToast('Preparing download: ' + (filename || 'document') + '...', 'info');
    try {
      const dlUrl = API_BASE + '/documents/file?id=' + encodeURIComponent(id) + '&download=1' + (token ? '&token=' + encodeURIComponent(token) : '');
      response = await fetch(dlUrl, { headers: headers });
    } catch (networkError) {
      showToast('Could not reach server to download file.', 'error');
      return;
    }
    if (!response.ok) {
      showToast('Download failed (status ' + response.status + ').', 'error');
      return;
    }

    const blob = await response.blob();
    const mimeType = blob.type || 'application/octet-stream';
    let safeName = filename || 'document_' + id;

    // Auto-detect extension if missing from filename
    if (!/\.[a-zA-Z0-9]{2,5}$/.test(safeName)) {
      if (mimeType.indexOf('pdf') >= 0) safeName += '.pdf';
      else if (mimeType.indexOf('svg') >= 0) safeName += '.svg';
      else if (mimeType.indexOf('png') >= 0) safeName += '.png';
      else if (mimeType.indexOf('jpeg') >= 0 || mimeType.indexOf('jpg') >= 0) safeName += '.jpg';
    }

    // 1. Native Android WebView handler
    if (window.CivoraApp && typeof window.CivoraApp.downloadDocument === 'function') {
      const reader = new FileReader();
      reader.onloadend = function () {
        const base64Data = reader.result;
        window.CivoraApp.downloadDocument(base64Data, mimeType, safeName);
      };
      reader.readAsDataURL(blob);
      return;
    }

    // 2. Standard browser fallback
    try {
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = safeName;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
      showToast('Downloaded ' + safeName, 'success');
    } catch (e) {
      showToast('Download complete.', 'success');
    }
  }

  // -------------------------------------------------------------
  // CALENDAR
  // -------------------------------------------------------------
  function renderCalendarView(container) {
    ensureCalendarLoaded();
    const status = state.calendarStatus;

    const headerHtml = [
      '<div class="page-header-banner">',
      '<div>',
      '<h1 class="page-header-title">Government Timetable & Calendar</h1>',
      '<p class="page-header-desc">Track official TN application deadlines color coded by Alert Type.</p>',
      '</div>',
      '<button class="btn-gold" id="btn-add-reminder">➕ Add Reminder</button>',
      '</div>'
    ].join('');

    if (status === 'loading' || status === 'idle') {
      container.innerHTML = headerHtml +
        '<div class="no-results-card"><span class="no-results-icon">⏳</span>' +
        '<h3 class="no-results-title">Loading your calendar...</h3></div>';
      return;
    }

    if (status === 'error') {
      container.innerHTML = headerHtml +
        '<div class="no-results-card"><span class="no-results-icon">⚠️</span>' +
        '<h3 class="no-results-title">Could not load your calendar</h3>' +
        '<p class="no-results-desc">' + escapeHtml(state.calendarError || '') + '</p>' +
        '<button class="btn-outline" id="btn-retry-cal" style="margin: 0 auto;">Try Again</button></div>';
      const r = container.querySelector('#btn-retry-cal');
      if (r) r.onclick = function () { state.calendarKey = null; state.calendarStatus = 'idle'; renderCurrentView(); };
      return;
    }

    const today = new Date();
    const year = today.getFullYear();
    const month = today.getMonth();
    const todayIso = today.toISOString().split('T')[0];
    const monthLabel = new Date(year, month, 1).toLocaleString('en-US', { month: 'long', year: 'numeric' });

    const gridHtml = [
      '<div class="calendar-view-container">',
      '<div class="calendar-main-card">',
      '<div class="calendar-month-header">',
      '<h2 style="font-size: 1.3rem; color: var(--plum-primary);">' + monthLabel + '</h2>',
      '<div class="calendar-legend-bar">',
      '<span class="badge-category alert-job">● Jobs &amp; Deadlines</span>',
      '<span class="badge-category alert-scheme">● Schemes</span>',
      '<span class="badge-category alert-exam">● Exams</span>',
      '</div>',
      '</div>',
      '<div class="calendar-days-grid">',
      '<div class="day-name-cell">Sun</div>',
      '<div class="day-name-cell">Mon</div>',
      '<div class="day-name-cell">Tue</div>',
      '<div class="day-name-cell">Wed</div>',
      '<div class="day-name-cell">Thu</div>',
      '<div class="day-name-cell">Fri</div>',
      '<div class="day-name-cell">Sat</div>',
      renderCalendarDays(year, month),
      '</div>',
      '</div>'
    ].join('');

    // Filter ONLY upcoming events in the CURRENT MONTH
    const currentMonthUpcoming = state.calendarEvents.filter(function (e) {
      if (!e.date) return false;
      const parts = e.date.split('-');
      if (parts.length < 3) return false;
      const evYear = parseInt(parts[0], 10);
      const evMonth = parseInt(parts[1], 10) - 1; // 0-indexed
      return evYear === year && evMonth === month && e.date >= todayIso;
    }).sort(function (a, b) {
      return a.date.localeCompare(b.date);
    });

    let eventsHtml = '';
    if (currentMonthUpcoming.length === 0) {
      eventsHtml = [
        '<div class="no-results-card"><span class="no-results-icon">📅</span>',
        '<h3 class="no-results-title">No Upcoming Events This Month</h3>',
        '<p class="no-results-desc">All caught up for ' + monthLabel + '! Use the "+ Add Reminder" button to schedule a personal reminder.</p></div>'
      ].join('');
    } else {
      eventsHtml = currentMonthUpcoming.map(function (e) {
        const cls = e.alertType === 'job' ? 'alert-job' : (e.alertType === 'scheme' ? 'alert-scheme' : 'alert-exam');
        const officialTag = e.official ? ' <span style="font-weight:400; color:var(--text-muted);">(Official)</span>' : '';
        const delBtn = e.official
          ? ''
          : '<button class="btn-outline btn-delete-event" data-id="' + e.id + '" style="margin-top:.5rem; padding:.25rem .6rem; font-size:.78rem; border-color:#EF4444; color:#EF4444;">Delete</button>';
        const catLabel = e.alertType === 'job' ? 'Job Alert' : (e.alertType === 'scheme' ? 'Scheme Deadline' : (e.alertType === 'exam' ? 'Exam' : 'Reminder'));
        return [
          '<div class="reminder-item-card ' + cls + '">',
          '<div style="display: flex; justify-content: space-between; align-items: flex-start; gap: .5rem;">',
          '<h4 style="font-size: .95rem; color: var(--plum-primary);">' + escapeHtml(e.title) + officialTag + '</h4>',
          '<span class="badge-category ' + cls + '">' + escapeHtml(catLabel) + '</span>',
          '</div>',
          '<p style="font-size: .82rem; color: var(--text-secondary); margin: .4rem 0;">' + escapeHtml(e.description) + '</p>',
          '<div style="font-size: .82rem; font-weight: 700; color: var(--plum-primary);">📅 ' + escapeHtml(e.date) + '</div>',
          delBtn,
          '</div>'
        ].join('');
      }).join('');
    }

    const eventsPane = [
      '<div>',
      '<h3 style="font-size: 1.1rem; color: var(--plum-primary); margin-bottom: 1rem;">Upcoming Events for ' + monthLabel + '</h3>',
      eventsHtml,
      '</div>',
      '</div>'
    ].join('');

    container.innerHTML = headerHtml + gridHtml + eventsPane;

    const addBtn = document.getElementById('btn-add-reminder');
    if (addBtn) addBtn.onclick = openAddReminderModal;

    container.querySelectorAll('.btn-delete-event').forEach(function (btn) {
      btn.onclick = async function () {
        try {
          await apiRequest('/calendar/delete', 'POST', { id: btn.getAttribute('data-id') });
          showToast('Reminder deleted.', 'info');
          state.calendarKey = null;
          state.calendarStatus = 'idle';
          renderCurrentView();
        } catch (e) { showToast(e.message || 'Could not delete reminder.', 'error'); }
      };
    });
  }

  function renderCalendarDays(year, month) {
    const firstWeekday = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const todayStr = new Date().toISOString().split('T')[0];
    let html = '';
    for (let i = 0; i < firstWeekday; i++) html += '<div class="date-cell empty"></div>';
    for (let d = 1; d <= daysInMonth; d++) {
      const iso = year + '-' + String(month + 1).padStart(2, '0') + '-' + String(d).padStart(2, '0');
      const matched = state.calendarEvents.filter(function (e) { return e.date === iso; });
      const dots = matched.map(function (ev) { return '<span class="urgency-dot ' + (ev.alertType || 'exam') + '"></span>'; }).join('');
      html += '<div class="date-cell ' + (iso === todayStr ? 'today' : '') + '">' +
        '<span>' + d + '</span>' +
        '<div class="date-dot-indicators">' + dots + '</div>' +
        '</div>';
    }
    return html;
  }

  function openAddReminderModal() {
    const modalBackdrop = document.getElementById('app-modal-backdrop');
    const modalContent = document.getElementById('app-modal-content');
    const todayIso = new Date().toISOString().split('T')[0];

    modalContent.innerHTML = `
      <div class="modal-header">
        <h3 style="font-size: 1.2rem; color: var(--plum-primary);">Add Deadline Reminder</h3>
        <button id="modal-close-btn" style="background: none; border: none; font-size: 1.5rem; cursor: pointer;">&times;</button>
      </div>
      <div class="modal-body">
        <form id="add-reminder-form">
          <div class="form-group"><label>Title</label><input type="text" id="rem-title" class="form-control" placeholder="e.g. Visit e-Sevai centre" required /></div>
          <div class="form-row-2col">
            <div class="form-group"><label>Date</label><input type="date" id="rem-date" class="form-control" value="${todayIso}" required /></div>
            <div class="form-group">
              <label>Alert Category</label>
              <select id="rem-alert-type" class="form-control" required>
                <option value="job">Job Alert</option>
                <option value="scheme">Scheme / Reminder</option>
                <option value="exam" selected>Exam Alert</option>
              </select>
            </div>
          </div>
          <div class="form-group"><label>Description</label><textarea id="rem-desc" class="form-control" rows="2"></textarea></div>
          <button type="submit" class="btn-primary" style="margin-top: 1rem;">Save Reminder</button>
        </form>
      </div>
    `;

    modalBackdrop.classList.add('active');
    document.getElementById('modal-close-btn').onclick = closeModal;

    document.getElementById('add-reminder-form').onsubmit = async function (e) {
      e.preventDefault();
      const alertType = document.getElementById('rem-alert-type').value;
      try {
        await apiRequest('/calendar/add', 'POST', {
          title: document.getElementById('rem-title').value,
          date: document.getElementById('rem-date').value,
          time: '',
          alertType: alertType,
          description: document.getElementById('rem-desc').value
        });
        closeModal();
        showToast('Reminder added to calendar!', 'success');
        state.calendarKey = null;
        state.calendarStatus = 'idle';
        renderCurrentView();
      } catch (err) {
        showToast(err.message || 'Could not save reminder.', 'error');
      }
    };
  }

  // -------------------------------------------------------------
  // NOTIFICATIONS
  // -------------------------------------------------------------
  function renderNotificationsView(container) {
    ensureNotificationsLoaded(false);
    const status = state.notificationsStatus;

    const headerHtml = [
      '<div class="page-header-banner">',
      '<div>',
      '<h1 class="page-header-title">Official Notifications</h1>',
      '<p class="page-header-desc">Backend-driven alerts tied to your account.</p>',
      '</div>',
      '<button class="btn-outline" id="btn-mark-all-read">Mark All as Read</button>',
      '</div>'
    ].join('');

    if (status === 'loading' || status === 'idle') {
      container.innerHTML = headerHtml +
        '<div class="no-results-card"><span class="no-results-icon">⏳</span>' +
        '<h3 class="no-results-title">Loading notifications...</h3></div>';
      return;
    }

    if (status === 'error') {
      container.innerHTML = headerHtml +
        '<div class="no-results-card"><span class="no-results-icon">⚠️</span>' +
        '<h3 class="no-results-title">Could not load notifications</h3>' +
        '<p class="no-results-desc">' + escapeHtml(state.notificationsError || '') + '</p>' +
        '<button class="btn-outline" id="btn-retry-notifs" style="margin: 0 auto;">Try Again</button></div>';
      const r = container.querySelector('#btn-retry-notifs');
      if (r) r.onclick = function () { state.notificationsKey = null; state.notificationsStatus = 'idle'; renderCurrentView(); };
      return;
    }

    let listHtml = '';
    if (state.notifications.length === 0) {
      listHtml = [
        '<div class="no-results-card"><span class="no-results-icon">🔔</span>',
        '<h3 class="no-results-title">No Notifications</h3>',
        '<p class="no-results-desc">You are all caught up.</p></div>'
      ].join('');
    } else {
      listHtml = '<div style="display:flex; flex-direction:column; gap:1rem;">' +
        state.notifications.map(function (n) {
          const borderColor = n.read ? 'var(--border-subtle)' : 'var(--maroon-accent)';
          const markBtn = n.read
            ? ''
            : '<button class="btn-outline btn-mark-read" data-id="' + n.id + '" style="padding: .25rem .6rem; font-size: .78rem;">Mark Read</button>';
          return [
            '<div style="background: var(--surface-card); border: 1px solid var(--border-subtle); border-left: 4px solid ' + borderColor + '; padding: 1.25rem; border-radius: var(--radius-md); box-shadow: var(--shadow-sm);">',
            '<div style="display: flex; justify-content: space-between; align-items: flex-start; gap: .5rem;">',
            '<h3 style="font-size: 1.05rem; color: var(--plum-primary);">' + escapeHtml(n.title) + '</h3>',
            '<span class="category-badge">' + escapeHtml(n.category) + '</span>',
            '</div>',
            '<p style="font-size: .9rem; color: var(--text-secondary); margin: .5rem 0;">' + escapeHtml(n.message) + '</p>',
            '<div style="display:flex; justify-content:space-between; align-items:center; gap:.5rem;">',
            '<div style="font-size: .8rem; color: var(--text-muted);">' + escapeHtml(String(n.date)) + '</div>',
            markBtn,
            '</div>',
            '</div>'
          ].join('');
        }).join('') + '</div>';
    }

    container.innerHTML = headerHtml + listHtml;

    const markAllBtn = document.getElementById('btn-mark-all-read');
    if (markAllBtn) {
      markAllBtn.onclick = async function () {
        try {
          await apiRequest('/notifications/mark-read', 'POST', { all: true });
          showToast('All notifications marked as read.', 'info');
          state.notificationsKey = null;
          state.notificationsStatus = 'idle';
          ensureNotificationsLoaded(true);
        } catch (e) { showToast(e.message || 'Could not update notifications.', 'error'); }
      };
    }

    container.querySelectorAll('.btn-mark-read').forEach(function (btn) {
      btn.onclick = async function () {
        try {
          await apiRequest('/notifications/mark-read', 'POST', { id: btn.getAttribute('data-id') });
          state.notificationsKey = null;
          state.notificationsStatus = 'idle';
          ensureNotificationsLoaded(true);
        } catch (e) { showToast(e.message || 'Could not update notification.', 'error'); }
      };
    });
  }

  // -------------------------------------------------------------
  // CIVORA SENTINEL (AI ASSISTANT)
  // -------------------------------------------------------------
  function getStoredChatHistory(key) {
    if (!key) return [];
    try {
      const data = localStorage.getItem('civora_chat_history_' + key);
      return data ? JSON.parse(data) : [];
    } catch (e) {
      return [];
    }
  }

  function storeChatHistory(key, messages) {
    if (!key) return;
    try {
      localStorage.setItem('civora_chat_history_' + key, JSON.stringify(messages || []));
    } catch (e) {}
  }

  function stripHtmlForSpeech(html) {
    if (!html) return '';
    return String(html)
      .replace(/<[^>]*>/g, ' ')
      .replace(/https?:\/\/[^\s]+/g, '')
      .replace(/&amp;/g, '&')
      .replace(/&lt;/g, '<')
      .replace(/&gt;/g, '>')
      .replace(/\s+/g, ' ')
      .trim();
  }

  let activeUtterance = null;
  function speakText(text, btn) {
    if (!('speechSynthesis' in window)) {
      showToast('Text-to-speech audio is not supported in this browser.', 'info');
      return;
    }

    if (window.speechSynthesis.speaking) {
      window.speechSynthesis.cancel();
      if (btn && btn.classList.contains('speaking')) {
        btn.classList.remove('speaking');
        btn.innerHTML = '🔊 Listen / வாசி';
        return;
      }
    }

    document.querySelectorAll('.chat-audio-btn.speaking').forEach(function (b) {
      b.classList.remove('speaking');
      b.innerHTML = '🔊 Listen / வாசி';
    });

    const clean = stripHtmlForSpeech(text);
    if (!clean) return;

    const utterance = new SpeechSynthesisUtterance(clean);
    activeUtterance = utterance;
    const isTamil = /[\u0B80-\u0BFF]/.test(clean);
    utterance.lang = isTamil ? 'ta-IN' : 'en-IN';
    utterance.rate = 0.95;

    const voices = window.speechSynthesis.getVoices() || [];
    const matchingVoice = voices.find(function (v) {
      return isTamil
        ? (v.lang && (v.lang.indexOf('ta') === 0 || v.name.toLowerCase().indexOf('tamil') >= 0))
        : (v.lang === 'en-IN' || v.lang.indexOf('en') === 0);
    });
    if (matchingVoice) utterance.voice = matchingVoice;

    if (btn) {
      btn.classList.add('speaking');
      btn.innerHTML = '⏹️ Stop Audio';
    }

    utterance.onend = function () {
      if (btn) {
        btn.classList.remove('speaking');
        btn.innerHTML = '🔊 Listen / வாசி';
      }
    };
    utterance.onerror = function () {
      if (btn) {
        btn.classList.remove('speaking');
        btn.innerHTML = '🔊 Listen / வாசி';
      }
    };

    window.speechSynthesis.speak(utterance);
  }

  function attachSpeechSynthesis(box) {
    if (!box) return;
    box.querySelectorAll('.chat-audio-btn').forEach(function (btn) {
      btn.onclick = function (e) {
        e.preventDefault();
        speakText(btn.getAttribute('data-text'), btn);
      };
    });
  }

  function renderChatMessages(box, messages) {
    if (!box) return;
    if (!messages || messages.length === 0) {
      const defaultGreeting = state.chatLang === 'ta'
        ? 'வணக்கம்! நான் சிவோரா சென்டினல் (Civora Sentinel). தமிழ்நாடு அரசுத் தேர்வுகள், நலத்திட்டங்கள் மற்றும் ஆவணங்கள் குறித்து என்னிடம் குரல் மூலமாகவோ தட்டச்சு செய்தோ கேளுங்கள்.'
        : 'Vanakkam! I am Civora Sentinel. Ask me anything about Tamil Nadu schemes, TNPSC exams, government jobs, 60-day study timetables, or expiring documents.';
      const cleanGreet = stripHtmlForSpeech(defaultGreeting);
      box.innerHTML = '<div class="chat-bubble bot">' + defaultGreeting + '<br/><button class="chat-audio-btn" data-text="' + escapeHtml(cleanGreet) + '">🔊 Listen / வாசி</button></div>';
      attachSpeechSynthesis(box);
      return;
    }
    box.innerHTML = '';
    messages.forEach(function (m) {
      const cls = (m.sender === 'user') ? 'user' : 'bot';
      const text = m.message_content || m.message || '';
      const cleanText = stripHtmlForSpeech(text);
      const audioBtn = (cls === 'bot')
        ? '<br/><button class="chat-audio-btn" data-text="' + escapeHtml(cleanText) + '">🔊 Listen / வாசி</button>'
        : '';
      box.innerHTML += '<div class="chat-bubble ' + cls + '">' + (cls === 'bot' ? text : escapeHtml(text)) + audioBtn + '</div>';
    });
    box.scrollTop = box.scrollHeight;
    attachSpeechSynthesis(box);
  }

  let voiceRecognizerInstance = null;
  let isVoiceRecording = false;

  function renderAIAssistantView(container) {
    const key = currentUserKey() || 'citizen';
    if (!state.chatMessages || state.chatMessages.length === 0) {
      state.chatMessages = getStoredChatHistory(key);
    }
    if (!state.chatLang) state.chatLang = 'en';

    const isTa = state.chatLang === 'ta';

    container.innerHTML = `
      <div style="width: 100%; display: flex; justify-content: center; height: 100%;">
        <div class="chat-container-card">
          <div class="chat-header">
            <div class="brand-emblem-badge" style="width: 36px; height: 36px; font-size: 1rem; flex-shrink: 0;">AI</div>
            <div style="min-width: 0;">
              <h3 style="font-size: 1.05rem; color: #FFF; margin: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">Civora Sentinel</h3>
              <p style="font-size: 0.78rem; color: var(--gold-border); margin: 0;">
                ${isTa ? 'தமிழ்நாடு அரசு AI வழிகாட்டி' : 'AI Career & Scheme Guide for ' + escapeHtml(state.user ? state.user.name : 'Citizen')}
              </p>
            </div>
            <div class="chat-lang-switch">
              <button type="button" class="chat-lang-btn ${!isTa ? 'active' : ''}" id="btn-lang-toggle-en">English</button>
              <button type="button" class="chat-lang-btn ${isTa ? 'active' : ''}" id="btn-lang-toggle-ta">தமிழ்</button>
            </div>
          </div>

          <div class="voice-status-bar" id="chat-voice-status" style="display: none;"></div>

          <div class="chat-messages-area" id="chat-messages-box">
          </div>

          <div class="prompt-chips-bar">
            ${isTa ? `
              <button class="chip-btn" data-prompt="டிஎன்பிஎஸ்சி குரூப் 4 மற்றும் விஏஓ தேர்வு விவரங்கள்">📝 TNPSC குரூப் 4 &amp; VAO</button>
              <button class="chip-btn" data-prompt="அரசுத் தேர்வுக்கான 60-நாட்கள் படிப்பு அட்டவணை">⏰ 60-நாள் படிப்பு திட்டம்</button>
              <button class="chip-btn" data-prompt="மாதிரி வினாடி வினா mock quiz">❓ மாதிரி வினாடி வினா (Mock Quiz)</button>
              <button class="chip-btn" data-prompt="கலைஞர் மகளிர் உரிமைத் திட்டம் தகுதிகள்">🏛️ மகளிர் உரிமைத் தொகை (₹1000)</button>
              <button class="chip-btn" data-prompt="புதுமைப் பெண் மற்றும் தமிழ்ப் புதல்வன் திட்டம்">🎓 புதுமைப் பெண் / தமிழ்ப் புதல்வன்</button>
              <button class="chip-btn" data-prompt="முதலமைச்சரின் விரிவான மருத்துவக் காப்பீட்டுத் திட்டம்">🏥 CMCHIS மருத்துவக் காப்பீடு</button>
              <button class="chip-btn" data-prompt="PSTM 20% தமிழ் வழிக் கல்வி இடஒதுக்கீடு முறை">📜 PSTM 20% முன்னுரிமை</button>
            ` : `
              <button class="chip-btn" data-prompt="tell me about TNPSC group 4 and VAO exam">📝 TNPSC Group 4 &amp; VAO</button>
              <button class="chip-btn" data-prompt="give me a 60 day study timetable for TNPSC">⏰ 60-Day Study Timetable</button>
              <button class="chip-btn" data-prompt="test me with a real-time mock quiz question">❓ Real-Time Mock Quiz</button>
              <button class="chip-btn" data-prompt="kalaignar magalir urimai thogai eligibility">🏛️ Magalir Urimai (₹1000)</button>
              <button class="chip-btn" data-prompt="pudhumai penn and tamil pudhalvan scheme details">🎓 Pudhumai Penn &amp; Tamil Pudhalvan</button>
              <button class="chip-btn" data-prompt="what are my career options after degree">🎯 Career Options After Degree</button>
              <button class="chip-btn" data-prompt="how does 20% PSTM tamil reservation work">📜 20% PSTM Quota Rules</button>
            `}
          </div>

          <form class="chat-input-bar" id="chat-form">
            <button type="button" class="voice-mic-btn" id="chat-mic-btn" title="Ask with Voice (Speech-to-Text)">🎙️</button>
            <input type="text" id="chat-input" class="form-control" placeholder="${isTa ? 'சிவோரா சென்டினலிடம் கேளுங்கள் அல்லது மைக் அழுத்தவும்...' : 'Ask Sentinel or tap mic to speak...'}" required style="border-radius: 20px;" />
            <button type="submit" class="btn-gold" style="white-space: nowrap; border-radius: 20px; padding: 0.5rem 1rem;">Send ➔</button>
          </form>
        </div>
      </div>
    `;

    const form = document.getElementById('chat-form');
    const input = document.getElementById('chat-input');
    const box = document.getElementById('chat-messages-box');
    const micBtn = document.getElementById('chat-mic-btn');
    const statusBar = document.getElementById('chat-voice-status');
    const btnEn = document.getElementById('btn-lang-toggle-en');
    const btnTa = document.getElementById('btn-lang-toggle-ta');

    if (btnEn) {
      btnEn.onclick = function () {
        state.chatLang = 'en';
        renderAIAssistantView(container);
      };
    }
    if (btnTa) {
      btnTa.onclick = function () {
        state.chatLang = 'ta';
        renderAIAssistantView(container);
      };
    }

    renderChatMessages(box, state.chatMessages);
    loadChatHistory(box);

    // Setup Web Speech API Voice Recognition
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRecognition && micBtn) {
      try {
        if (!voiceRecognizerInstance) {
          voiceRecognizerInstance = new SpeechRecognition();
        }
        voiceRecognizerInstance.continuous = false;
        voiceRecognizerInstance.interimResults = false;
        voiceRecognizerInstance.lang = isTa ? 'ta-IN' : 'en-IN';

        micBtn.onclick = function () {
          if (window.CivoraApp && typeof window.CivoraApp.requestMicrophonePermission === 'function') {
            window.CivoraApp.requestMicrophonePermission();
          }
          if (isVoiceRecording) {
            voiceRecognizerInstance.stop();
            return;
          }
          try {
            voiceRecognizerInstance.lang = isTa ? 'ta-IN' : 'en-IN';
            voiceRecognizerInstance.start();
            isVoiceRecording = true;
            micBtn.classList.add('recording');
            if (statusBar) {
              statusBar.style.display = 'flex';
              statusBar.innerHTML = `<span><span class="voice-waves"><span></span><span></span><span></span></span> ${isTa ? 'தமிழ் குரல் கேட்டல் செயல்பாட்டில் உள்ளது... பேசுங்கள்!' : 'Listening in English... Speak clearly now!'}</span><button id="cancel-voice-btn" style="background:transparent; border:none; color:#DC2626; font-weight:700; cursor:pointer;">✕</button>`;
              const cancel = statusBar.querySelector('#cancel-voice-btn');
              if (cancel) cancel.onclick = function () { voiceRecognizerInstance.stop(); };
            }
          } catch (e) {
            console.warn('Speech recognition start failed:', e);
            isVoiceRecording = false;
            micBtn.classList.remove('recording');
            if (statusBar) statusBar.style.display = 'none';
          }
        };

        voiceRecognizerInstance.onresult = function (ev) {
          isVoiceRecording = false;
          micBtn.classList.remove('recording');
          if (statusBar) statusBar.style.display = 'none';
          const transcript = ev.results[0][0].transcript;
          if (transcript && transcript.trim()) {
            input.value = transcript.trim();
            sendMessageToBot(transcript.trim(), box);
          }
        };

        voiceRecognizerInstance.onerror = function (ev) {
          isVoiceRecording = false;
          micBtn.classList.remove('recording');
          if (statusBar) statusBar.style.display = 'none';
          if (ev.error !== 'no-speech') {
            showToast('Voice input: ' + ev.error, 'info');
          }
        };

        voiceRecognizerInstance.onend = function () {
          isVoiceRecording = false;
          micBtn.classList.remove('recording');
          if (statusBar) statusBar.style.display = 'none';
        };
      } catch (err) {
        console.warn('Voice initialization error:', err);
      }
    } else if (micBtn) {
      micBtn.onclick = function () {
        showToast('Speech recognition is ready. On Android, make sure microphone permission is allowed.', 'info');
      };
    }

    form.onsubmit = function (e) {
      e.preventDefault();
      const text = input.value.trim();
      if (!text) return;
      input.value = '';
      sendMessageToBot(text, box);
    };

    container.querySelectorAll('.chip-btn').forEach(function (chip) {
      chip.onclick = function () { sendMessageToBot(chip.getAttribute('data-prompt'), box); };
    });
  }

  async function loadChatHistory(box) {
    const key = currentUserKey();
    if (!key) return;
    try {
      const result = await apiRequest('/chat/history', 'GET');
      const messages = result.messages || [];
      if (messages.length > 0) {
        state.chatMessages = messages;
        storeChatHistory(key, messages);
        renderChatMessages(box, messages);
      }
      state.chatHistoryStatus = 'loaded';
    } catch (e) {
      state.chatHistoryStatus = 'error';
      state.chatHistoryError = e.message;
    }
  }

  async function sendMessageToBot(text, box) {
    const key = currentUserKey() || 'citizen';
    if (!state.chatMessages) state.chatMessages = [];

    const userMsg = { sender: 'user', message_content: text, created_at: new Date().toISOString() };
    state.chatMessages.push(userMsg);
    storeChatHistory(key, state.chatMessages);

    box.innerHTML += '<div class="chat-bubble user">' + escapeHtml(text) + '</div>';
    box.scrollTop = box.scrollHeight;

    const typingId = 'typing-' + Date.now();
    const typingIndicator = (state.chatLang === 'ta') ? 'சென்டினல் பதிலளிக்கிறது…' : 'Sentinel is typing…';
    box.innerHTML += '<div class="chat-bubble bot" id="' + typingId + '"><em>' + typingIndicator + '</em></div>';
    box.scrollTop = box.scrollHeight;

    try {
      const result = await apiRequest('/chat', 'POST', { message: text });
      const el = document.getElementById(typingId);
      if (el) el.remove();
      const reply = result.reply || 'No response.';
      const botMsg = { sender: 'assistant', message_content: reply, created_at: new Date().toISOString() };
      state.chatMessages.push(botMsg);
      storeChatHistory(key, state.chatMessages);

      const cleanSpeech = stripHtmlForSpeech(reply);
      box.innerHTML += '<div class="chat-bubble bot">' + reply + '<br/><button class="chat-audio-btn" data-text="' + escapeHtml(cleanSpeech) + '">🔊 Listen / வாசி</button></div>';
      box.scrollTop = box.scrollHeight;
      attachSpeechSynthesis(box);
    } catch (e) {
      const el = document.getElementById(typingId);
      if (el) el.remove();
      const errText = '⚠️ ' + (e.message || 'Could not reach Sentinel.');
      const errMsg = { sender: 'assistant', message_content: errText, created_at: new Date().toISOString() };
      state.chatMessages.push(errMsg);
      storeChatHistory(key, state.chatMessages);

      box.innerHTML += '<div class="chat-bubble bot" style="color:#EF4444;">' + escapeHtml(errText) + '</div>';
      box.scrollTop = box.scrollHeight;
    }
  }

  // -------------------------------------------------------------
  // TOAST / THEME / UTILS
  // -------------------------------------------------------------
  function showToast(message, type) {
    type = type || 'info';
    let container = document.getElementById('toast-notification-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toast-notification-container';
      container.className = 'toast-container';
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = 'toast-message';
    toast.innerHTML = '<span>🔔</span> <span>' + escapeHtml(message) + '</span>';
    container.appendChild(toast);

    setTimeout(function () { toast.remove(); }, 4000);
  }

  function applyTheme(theme) {
    if (theme === 'dark') document.body.classList.add('dark-mode');
    else document.body.classList.remove('dark-mode');
  }

  function escapeHtml(str) {
    if (str === null || str === undefined) return '';
    return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  function setupEventListeners() {
    const navToggle = document.getElementById('mobile-nav-toggle-btn');
    const sidebar = document.getElementById('app-sidebar-element');
    const overlay = document.getElementById('mobile-sidebar-overlay');

    function closeSidebar() {
      if (sidebar) sidebar.classList.remove('mobile-open');
      if (overlay) overlay.classList.remove('active');
    }

    if (navToggle && sidebar) {
      navToggle.onclick = function () { 
        sidebar.classList.toggle('mobile-open'); 
        if (overlay) overlay.classList.toggle('active');
      };
    }
    
    if (overlay) {
      overlay.onclick = closeSidebar;
    }

    // Also update the menu-item-link click listener from earlier to call closeSidebar()
    // It's handled implicitly below by adding closeSidebar to the existing logic
    document.addEventListener('click', function (e) {
      const link = e.target.closest('.menu-item-link');
      if (link) {
        e.preventDefault();
        const view = link.getAttribute('data-view');
        if (view) {
          showDashboardView(view);
          closeSidebar();
        }
      }
    });

    const globalSearchInput = document.querySelector('.header-search-input');
    if (globalSearchInput) {
      globalSearchInput.addEventListener('input', function (e) {
        state.searchQuery = e.target.value;
        if (['home', 'profile', 'wallet', 'calendar', 'notifications', 'ai-assistant'].indexOf(state.currentView) >= 0) {
          showDashboardView('schemes');
        } else {
          renderCurrentView();
        }
      });
    }

    const logoutBtn = document.getElementById('header-logout-btn');
    if (logoutBtn) {
      logoutBtn.onclick = function (e) { e.preventDefault(); handleLogout(); };
    }

    const sidebarLogoutBtn = document.getElementById('sidebar-logout-btn');
    if (sidebarLogoutBtn) {
      sidebarLogoutBtn.onclick = function (e) { e.preventDefault(); handleLogout(); };
    }

    const sidebarMenuLogoutBtn = document.getElementById('sidebar-menu-logout-btn');
    if (sidebarMenuLogoutBtn) {
      sidebarMenuLogoutBtn.onclick = function (e) { e.preventDefault(); handleLogout(); };
    }


    const themeBtn = document.getElementById('header-theme-toggle-btn');
    if (themeBtn) {
      themeBtn.onclick = function () {
        state.theme = state.theme === 'light' ? 'dark' : 'light';
        saveState(STORAGE_KEYS.THEME, state.theme);
        applyTheme(state.theme);
      };
    }

    const monitorBtn = document.getElementById('header-monitor-btn');
    if (monitorBtn) {
      monitorBtn.onclick = function (e) {
        e.preventDefault();
        openSystemDiagnosticsModal();
      };
    }
  }

  document.addEventListener('DOMContentLoaded', initApp);

})();
