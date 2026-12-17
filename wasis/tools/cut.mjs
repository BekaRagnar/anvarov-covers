// node cut.mjs in.jpg out.png  (npm i @imgly/background-removal-node in the same folder first)
import {removeBackground} from '@imgly/background-removal-node';
import fs from 'fs'; import path from 'path';
const [i,o]=process.argv.slice(2);
const b=await removeBackground('file://'+path.resolve(i),{model:'medium',output:{format:'image/png'}});
fs.writeFileSync(o,Buffer.from(await b.arrayBuffer()));
