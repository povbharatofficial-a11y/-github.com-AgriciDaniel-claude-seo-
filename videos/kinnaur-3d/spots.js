// ground kept free of mapped houses and wild trees: [x, z, radius]
const L = []; for (let x = -400; x <= -80; x += 40) for (const z of [1440, 1500, 1560, 1620]) L.push([x, z, 42]);
export const GAPS = [...L, [-712, 1563, 24], [-735, 1545, 17], [1503, -1782, 30], [1552, -1712, 17], [17392, 19986, 13], [17428, 19992, 13], [17350, 20010, 16]];
