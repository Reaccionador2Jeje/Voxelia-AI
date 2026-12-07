import { system, world } from '@minecraft/server';

const MAX_BLOCKS = 1200;

function blockAt(dimension, x, y, z, type) {
  const block = dimension.getBlock({ x, y, z });
  if (block && block.isAir) block.setType(type);
}

function buildHouse(player) {
  const dimension = player.dimension;
  const base = {
    x: Math.floor(player.location.x) + 2,
    y: Math.floor(player.location.y),
    z: Math.floor(player.location.z) + 2,
  };
  let placed = 0;
  const put = (x, y, z, type) => {
    if (placed >= MAX_BLOCKS) return;
    blockAt(dimension, base.x + x, base.y + y, base.z + z, type);
    placed++;
  };
  for (let x = 0; x < 7; x++) for (let z = 0; z < 7; z++) put(x, 0, z, 'minecraft:oak_planks');
  for (let y = 1; y <= 4; y++) {
    for (let x = 0; x < 7; x++) {
      put(x, y, 0, 'minecraft:oak_planks');
      put(x, y, 6, 'minecraft:oak_planks');
    }
    for (let z = 1; z < 6; z++) {
      put(0, y, z, 'minecraft:oak_planks');
      put(6, y, z, 'minecraft:oak_planks');
    }
  }
  for (let x = 0; x < 7; x++) for (let z = 0; z < 7; z++) put(x, 5, z, 'minecraft:spruce_planks');
  put(3, 1, 0, 'minecraft:air'); put(3, 2, 0, 'minecraft:air');
  put(2, 2, 0, 'minecraft:glass'); put(4, 2, 0, 'minecraft:glass');
  player.sendMessage(`§aVoxelia: estructura creada (${placed} posiciones procesadas).`);
}

function buildTower(player) {
  const dimension = player.dimension;
  const x0 = Math.floor(player.location.x) + 2;
  const y0 = Math.floor(player.location.y);
  const z0 = Math.floor(player.location.z) + 2;
  let placed = 0;
  for (let y = 0; y < 12; y++) {
    for (let x = 0; x < 5; x++) for (let z = 0; z < 5; z++) {
      if (x === 0 || x === 4 || z === 0 || z === 4) {
        blockAt(dimension, x0 + x, y0 + y, z0 + z, 'minecraft:stone_bricks');
        placed++;
      }
    }
  }
  player.sendMessage(`§aVoxelia: torre creada (${placed} posiciones procesadas).`);
}

world.beforeEvents.chatSend.subscribe((event) => {
  const message = event.message.trim();
  if (!message.toLowerCase().startsWith('!voxelia ')) return;
  event.cancel = true;
  const request = message.slice(9).toLowerCase();
  system.run(() => {
    if (request.includes('torre')) buildTower(event.sender);
    else if (request.includes('casa') || request.includes('house')) buildHouse(event.sender);
    else event.sender.sendMessage('§eVoxelia: prueba !voxelia casa o !voxelia torre.');
  });
});
