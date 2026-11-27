// The game starts once the bought-in models and photo textures (assets.js) are ready: the props and the surface
// painters use them synchronously, and the first materials are made as main.js loads.
import { loadAssets } from './assets.js';

loadAssets().catch((e) => globalThis.console.warn('assets', e)).then(() => import('./main.js'));
