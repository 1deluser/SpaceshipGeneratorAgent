import { Rng, hash32 } from '../core/rng.js';

const FIRST = [
  'Aether', 'Vanguard', 'Halcyon', 'Meridian', 'Nova', 'Zenith', 'Onyx', 'Lumen',
  'Aegis', 'Corvus', 'Vesper', 'Solstice', 'Quasar', 'Talon', 'Ember', 'Oriel',
  'Ascella', 'Cygnet', 'Drift', 'Eos', 'Ferro', 'Glaive', 'Helix', 'Ion',
  'Kestrel', 'Lyra', 'Mistral', 'Nimbus', 'Orion', 'Pallas', 'Raptor', 'Sable',
  'Tessera', 'Umbra', 'Vector', 'Wraith', 'Zephyr', 'Altair', 'Boreal', 'Cinder',
];
const SECOND = [
  'Interceptor', 'Runner', 'Scout', 'Lancer', 'Frigate', 'Voyager', 'Sentinel',
  'Corsair', 'Wayfarer', 'Pathfinder', 'Dart', 'Spear', 'Arrow', 'Comet',
  'Harbinger', 'Nomad', 'Sparrow', 'Tempest', 'Warden', 'Pilgrim', 'Ranger',
  'Strider', 'Kite', 'Glider', 'Falcon', 'Osprey', 'Peregrine', 'Swallow',
];

export function generateName(seed = 1) {
  const rng = new Rng(seed * 2654435761 + 17);
  const a = rng.pick(FIRST);
  const b = rng.pick(SECOND);
  const num = (hash32(`${a}${b}${seed}`) % 900) + 100;
  return { name: `${a} ${b}`, registry: `VX-${num}` };
}

export const autoName = (seed) => generateName(seed).name;
