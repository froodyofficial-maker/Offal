// The game starts once the bought-in models and photo textures (assets.js) are ready: the props and the surface
// painters use them synchronously, and the first materials are made as main.js loads.
import { loadAssets } from './assets.js';
import { loadBodies } from './bodies.js';
import { loadMachines } from './machines.js';

Promise.all([loadAssets(), loadBodies(), loadMachines()]).catch((e) => globalThis.console.warn('assets', e)).then(() => import('./main.js'));
