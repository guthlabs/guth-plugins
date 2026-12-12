(() => {
  'use strict';
  const wall = document.querySelector('[data-auth-wall]');
  if (!wall) return;
  const status = wall.querySelector('[data-auth-status]');
  const error = wall.querySelector('[data-auth-error]');
  const panel = wall.querySelector('.guth-auth-panel');
  const form = wall.querySelector('[data-auth-form="signin"]');
  let busy = false;

  const messages = Object.freeze({
    auth_credentials_rejected: 'That email and password do not match a Guth account.',
    auth_email_unconfirmed: 'Confirm your email with Guth, then try signing in again.',
    auth_rate_limited: 'Too many tries. Wait a minute, then try again.',
    auth_mfa_required: 'This account needs an additional sign-in step that this Plugin sign-in flow does not support yet.',
    auth_service_unavailable: 'Guth sign-in is not answering right now. Try again in a minute.',
    auth_session_unavailable: 'Guth could not verify the account session. Try again in a minute.',
    auth_session_not_created: 'Guth did not create a sign-in session. Try again.',
    auth_session_not_confirmed: 'Guth could not confirm your sign-in. Try again.',
    auth_protocol_invalid: 'Guth returned a response Plugin could not verify. Try again.',
    auth_session_protection_unavailable: 'Plugin could not protect the local account session. Check Windows security components, then try again.',
    auth_session_store_failed: 'Plugin could not save the protected account session. Try again.',
    auth_login_unavailable: 'Plugin could not start its sign-in page. Close it and try again.'
  });
  const message = (ok = '', bad = '') => { status.textContent = ok; error.textContent = bad; };
  const request = async (path, body) => {
    const response = await fetch(path, {
      method: 'POST', credentials: 'same-origin', cache: 'no-store',
      headers: {'Content-Type': 'application/json', Accept: 'application/json'},
      body: JSON.stringify(body)
    });
    const value = await response.json().catch(() => ({}));
    if (!response.ok) {
      const failure = new Error('AUTH_REQUEST_FAILED');
      failure.code = typeof value.error === 'string' ? value.error : 'AUTH_REQUEST_FAILED';
      failure.status = response.status;
      throw failure;
    }
    return value;
  };
  const setBusy = (value) => {
    busy = value;
    form?.querySelectorAll('button[type="submit"]').forEach((button) => { button.disabled = value; });
  };
  const showVerified = () => {
    form?.reset();
    if (panel) panel.hidden = true;
    message('Signed in. You may close this page.');
  };

  form?.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (busy || !form.reportValidity()) return;
    setBusy(true);
    message('Signing you in…');
    try {
      const value = await request('/api/auth/sign-in', {
        email: form.elements.identifier.value.trim(),
        password: form.elements.password.value
      });
      if (value.authenticated !== true) throw Object.assign(new Error('AUTH_UNCONFIRMED'), {code: 'auth_session_not_confirmed'});
      showVerified();
    } catch (failure) {
      message('', messages[failure?.code] || 'Guth could not confirm your sign-in. Please try again.');
    } finally {
      if (form?.elements?.password) form.elements.password.value = '';
      setBusy(false);
    }
  });

  void request('/api/auth/session', {}).then((value) => {
    if (value.authenticated === true) showVerified();
  }).catch(() => {});
})();
