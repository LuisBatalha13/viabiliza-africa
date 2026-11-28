const localtunnel = require('localtunnel');

// Mantém o processo Node.js ativo indefinidamente
setInterval(() => {}, 1000 * 60 * 60);

async function startFrontendTunnel() {
  try {
    const tunnel = await localtunnel({ port: 3000, subdomain: 'viabiliza-africa-demo' });
    console.log(`[Localtunnel Frontend] Online: ${tunnel.url}`);

    tunnel.on('close', () => {
      console.log('[Localtunnel Frontend] Fechado. Reconectando em 3s...');
      setTimeout(startFrontendTunnel, 3000);
    });

    tunnel.on('error', (err) => {
      console.error('[Localtunnel Frontend] Erro:', err.message);
      setTimeout(startFrontendTunnel, 3000);
    });
  } catch (err) {
    console.error('[Localtunnel Frontend] Falha ao iniciar:', err.message);
    setTimeout(startFrontendTunnel, 5000);
  }
}

async function startBackendTunnel() {
  try {
    const tunnel = await localtunnel({ port: 5050, subdomain: 'viabiliza-africa-api' });
    console.log(`[Localtunnel Backend] Online: ${tunnel.url}`);

    tunnel.on('close', () => {
      console.log('[Localtunnel Backend] Fechado. Reconectando em 3s...');
      setTimeout(startBackendTunnel, 3000);
    });

    tunnel.on('error', (err) => {
      console.error('[Localtunnel Backend] Erro:', err.message);
      setTimeout(startBackendTunnel, 3000);
    });
  } catch (err) {
    console.error('[Localtunnel Backend] Falha ao iniciar:', err.message);
    setTimeout(startBackendTunnel, 5000);
  }
}

startFrontendTunnel();
startBackendTunnel();
