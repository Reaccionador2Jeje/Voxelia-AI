const MODEL = "@cf/google/gemma-4-26b-a4b-it";
const MAX_BLOCKS = 4096;
const MAX_COORD = 32;
const ALLOWED = new Set([
  "minecraft:stone","minecraft:stone_bricks","minecraft:bricks","minecraft:oak_planks",
  "minecraft:spruce_planks","minecraft:birch_planks","minecraft:dark_oak_planks",
  "minecraft:deepslate_bricks","minecraft:sandstone","minecraft:cobblestone",
  "minecraft:mossy_cobblestone","minecraft:glass","minecraft:oak_log","minecraft:oak_fence",
  "minecraft:stone_brick_stairs","minecraft:lantern","minecraft:torch","minecraft:grass_block",
  "minecraft:dirt","minecraft:oak_leaves","minecraft:flowering_azalea_leaves",
  "minecraft:poppy","minecraft:dandelion"
]);
const SYSTEM = `Eres el generador de planos de Voxelia AI para Minecraft. Responde SOLO con un objeto JSON válido, sin markdown ni texto extra, con estas claves exactas: title, structure, material, placements. placements es una lista de objetos con x,y,z enteros y block (identificador Minecraft). El plano debe ser una construcción reconocible, detallada y coherente con la solicitud. Usa máximo 4096 bloques, coordenadas entre -32 y 32 en cada eje, sin duplicados. Usa solo bloques de esta lista: ${[...ALLOWED].join(", ")}. No generes comandos, código, NBT ni bloques fuera de la lista. title máximo 64 caracteres.`;

function localPlan(prompt) {
  const words = prompt.toLocaleLowerCase("es");
  const material = words.includes("madera") ? "minecraft:oak_planks" :
    words.includes("oscuro") ? "minecraft:deepslate_bricks" :
    words.includes("arena") ? "minecraft:sandstone" :
    words.includes("ladrillo") ? "minecraft:bricks" :
    words.includes("pino") ? "minecraft:spruce_planks" : "minecraft:stone_bricks";
  const placements = [];
  const put = (x,y,z,block=material) => placements.push({x,y,z,block});
  const floor = (w,d,b=material,y=0) => {
    for(let x=-Math.floor(w/2);x<=Math.floor(w/2);x++)
      for(let z=-Math.floor(d/2);z<=Math.floor(d/2);z++) put(x,y,z,b);
  };
  let title="Torre de vigilancia", structure="torre";
  if(words.includes("casa")) {
    title="Casa acogedora"; structure="casa"; floor(7,7,"minecraft:oak_planks");
    for(let y=1;y<=4;y++) for(let x=-3;x<=3;x++) for(let z=-3;z<=3;z++)
      if((Math.abs(x)===3||Math.abs(z)===3) && !(z===3&&x===0&&y<=2) &&
        !(y===2||y===3) || ((Math.abs(x)===3||Math.abs(z)===3) && !(z===3&&x===0&&y<=2) && !(y===2||y===3))) {
        if(!((y===2||y===3)&&((Math.abs(x)===3&&z===0)||(Math.abs(z)===3&&(x===-2||x===2))))) put(x,y,z,"minecraft:oak_planks");
      }
    for(const [y,r] of [[5,3],[6,2],[7,1]]) for(let x=-r;x<=r;x++) for(let z=-r;z<=r;z++) put(x,y,z,"minecraft:spruce_planks");
  } else if(words.includes("jardín")||words.includes("jardin")) {
    title="Jardín del bosque";structure="jardín";floor(9,9,"minecraft:grass_block");
    for(const [x,z] of [[-3,-3],[3,-3],[-3,3],[3,3]]) {put(x,1,z,"minecraft:oak_log");for(let dx=-1;dx<=1;dx++)for(let dz=-1;dz<=1;dz++)if(Math.abs(dx)+Math.abs(dz)<=2)put(x+dx,2,z+dz,"minecraft:oak_leaves");}
    for(const [x,z,b] of [[-1,-1,"minecraft:poppy"],[1,1,"minecraft:dandelion"],[-1,1,"minecraft:dandelion"],[1,-1,"minecraft:poppy"]])put(x,1,z,b);
  } else if(words.includes("puente")) {
    title="Puente del valle";structure="puente";
    for(let x=-5;x<=5;x++){for(let z=-1;z<=1;z++)put(x,0,z);if(x!==-5&&x!==5)for(const z of [-1,1])put(x,1,z,"minecraft:oak_fence");}
    for(const x of [-5,5])for(let y=1;y<=3;y++)for(const z of [-1,1])put(x,y,z,"minecraft:oak_log");
  } else if(words.includes("castillo")) {
    title="Castillo de frontera";structure="castillo";floor(11,11);
    for(let y=1;y<=5;y++)for(let x=-5;x<=5;x++)for(let z=-5;z<=5;z++)if(Math.abs(x)===5||Math.abs(z)===5){if(!(z===5&&Math.abs(x)<=1&&y<=3))put(x,y,z);}
    for(const [x,z] of [[-5,-5],[5,-5],[-5,5],[5,5]])for(let y=6;y<=9;y++)put(x,y,z,"minecraft:stone_bricks");
    floor(11,11,material,5);
  } else {
    floor(5,5);for(let y=1;y<=8;y++)for(let x=-2;x<=2;x++)for(let z=-2;z<=2;z++)if(Math.abs(x)===2||Math.abs(z)===2)put(x,y,z);
    floor(5,5,material,9);
  }
  const unique=new Map();
  for(const p of placements){
    const key=p.x+","+p.y+","+p.z;
    const previous=unique.get(key);
    if(previous&&previous.block!==p.block) throw new Error("Plano local con bloques incompatibles.");
    unique.set(key,p);
  }
  return {title,prompt,structure,material,placements:validate({title,prompt,structure,material,placements:[...unique.values()]}).placements};
}
function validate(plan) {
  if(!plan||typeof plan!=="object"||typeof plan.title!=="string"||!plan.title.trim()||plan.title.length>64||
     typeof plan.structure!=="string"||typeof plan.material!=="string"||!Array.isArray(plan.placements)||
     plan.placements.length<1||plan.placements.length>MAX_BLOCKS) throw new Error("El modelo no devolvió un plano válido.");
  const seen=new Set(), clean=[];
  for(const p of plan.placements){
    if(!p||!Number.isInteger(p.x)||!Number.isInteger(p.y)||!Number.isInteger(p.z)||
       Math.abs(p.x)>MAX_COORD||Math.abs(p.y)>MAX_COORD||Math.abs(p.z)>MAX_COORD||
       !ALLOWED.has(p.block)) throw new Error("El plano contiene coordenadas o bloques no permitidos.");
    const key=p.x+","+p.y+","+p.z;
    if(seen.has(key)) throw new Error("El plano contiene posiciones duplicadas.");
    seen.add(key);clean.push({x:p.x,y:p.y,z:p.z,block:p.block});
  }
  clean.sort((a,b)=>a.x-b.x||a.y-b.y||a.z-b.z);
  return {...plan,placements:clean};
}
function parseModelText(result) {
  let value=typeof result==="string"?result:(result?.response??result?.result??result?.output_text);
  if(typeof value!=="string"&&result?.choices?.[0]?.message?.content)value=result.choices[0].message.content;
  if(typeof value!=="string")throw new Error("El modelo no devolvió texto.");
  const trimmed=value.trim().replace(/^\`\`\`(?:json)?\s*/i,"").replace(/\s*\`\`\`$/,"");
  const start=trimmed.indexOf("{"),end=trimmed.lastIndexOf("}");
  if(start<0||end<=start)throw new Error("La respuesta del modelo no contiene JSON.");
  return JSON.parse(trimmed.slice(start,end+1));
}
async function generateAI(prompt,env) {
  if(!env.MODEL||typeof env.MODEL.fetch!=="function")throw new Error("El servicio privado del modelo no está enlazado a Voxelia.");
  let lastError;
  for(let attempt=0;attempt<2;attempt++){
    try{
      const messages=[{role:"system",content:SYSTEM+(lastError?" Corrige el error anterior: "+lastError:"")},{role:"user",content:prompt}];
      const response=await env.MODEL.fetch(new Request("https://voxelia-ai-model/generate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({messages})}));
      const result=await response.json();
      if(!response.ok)throw new Error(result?.error||"Workers AI no pudo completar la solicitud.");
      return validate(parseModelText(result));
    }catch(error){lastError=String(error?.message||error);}
  }
  throw new Error(lastError||"El modelo no pudo generar el plano.");
}
const encoder=new TextEncoder();
function crc32(bytes){let c=0xffffffff;for(const b of bytes){c^=b;for(let k=0;k<8;k++)c=(c>>>1)^((c&1)?0xedb88320:0);}return(c^0xffffffff)>>>0;}
function u16(v){return new Uint8Array([v&255,(v>>>8)&255]);}
function u32(v){return new Uint8Array([v&255,(v>>>8)&255,(v>>>16)&255,(v>>>24)&255]);}
function join(parts){const size=parts.reduce((n,p)=>n+p.length,0),out=new Uint8Array(size);let offset=0;for(const p of parts){out.set(p,offset);offset+=p.length;}return out;}
function zip(entries){
  const local=[],central=[];let offset=0;
  for(const [name,value] of entries){
    const filename=encoder.encode(name),data=typeof value==="string"?encoder.encode(value):value,crc=crc32(data);
    const header=join([u32(0x04034b50),u16(20),u16(0x0800),u16(0),u16(0),u16(0x21),u32(crc),u32(data.length),u32(data.length),u16(filename.length),u16(0),filename]);
    local.push(header,data);
    const dir=join([u32(0x02014b50),u16(20),u16(20),u16(0x0800),u16(0),u16(0),u16(0x21),u32(crc),u32(data.length),u32(data.length),u16(filename.length),u16(0),u16(0),u16(0),u16(0),u32(0),u32(offset),filename]);
    central.push(dir);offset+=header.length+data.length;
  }
  const directory=join(central),end=join([u32(0x06054b50),u16(0),u16(0),u16(entries.length),u16(entries.length),u32(directory.length),u32(offset),u16(0)]);
  return join([...local,directory,end]);
}
function buildPacks(plan){
  const uuid=()=>crypto.randomUUID();
  const commands=plan.placements.map(p=>`setblock ~${p.x} ~${p.y} ~${p.z} ${p.block} keep`).join("\n");
  const common="# Generated by Voxelia AI. Review PREVIEW.txt before running.\n# Safe mode: keep only places blocks in air; existing blocks are not replaced.\n";
  const javaFunction=common+"# Run at the desired origin: execute as @s at @s run function voxelia:build\n"+commands+"\n";
  const bedrockFunction=common+"# In Bedrock, stand at the desired origin and run: /function build\n"+commands+"\n";
  const java=zip([
    ["pack.mcmeta",JSON.stringify({pack:{pack_format:48,description:"Voxelia AI | Generated structure"}},null,2)+"\n"],
    ["data/voxelia/function/build.mcfunction",javaFunction]
  ]);
  const manifest={format_version:2,header:{name:"Voxelia AI - "+plan.title.slice(0,48),description:"Generated structure: "+plan.title,uuid:uuid(),version:[1,0,0],min_engine_version:[1,21,80]},modules:[{type:"data",uuid:uuid(),version:[1,0,0]}]};
  const bedrockReadme="VOXELIA AI - BEDROCK BUILD\n==========================\n\nStructure: "+plan.title+"\nBlocks: "+plan.placements.length+"\n\nINSTALLATION\n1. Open this .mcpack file on your device to import it into Minecraft.\n2. Activate the Voxelia AI behavior pack in your world.\n3. Enable cheats for this world.\n4. Stand where the CENTER of the build should be, then run: /function build\n\nThe function uses 'keep': existing blocks are not replaced.\n";
  const bedrock=zip([
    ["manifest.json",JSON.stringify(manifest,null,2)+"\n"],
    ["functions/build.mcfunction",bedrockFunction],
    ["VOXELIA-README.txt",bedrockReadme]
  ]);
  const blueprint={schema_version:1,title:plan.title,prompt:plan.prompt,structure:plan.structure,material:plan.material,placements:plan.placements};
  const preview=plan.title+"\nPrompt: "+plan.prompt+"\nBlocks: "+plan.placements.length+"\nOrigin: executor position (feet)\nPlacement: keep (existing blocks are never replaced)\nReview this file and blueprint.json before running the build function.\n";
  const bundle=zip([
    ["voxelia-java-datapack.zip",java],["voxelia-bedrock-pack.mcpack",bedrock],
    ["blueprint.json",JSON.stringify(blueprint,null,2)+"\n"],["PREVIEW.txt",preview]
  ]);
  return {title:plan.title,blocks:plan.placements.length,placements:plan.placements,preview,bundle:toBase64(bundle)};
}
function toBase64(bytes){let binary="";const chunk=0x8000;for(let i=0;i<bytes.length;i+=chunk)binary+=String.fromCharCode(...bytes.subarray(i,i+chunk));return btoa(binary);}
export async function onRequestPost({request,env}) {
  try{
    const length=Number(request.headers.get("content-length")||0);
    if(length>16384)return Response.json({error:"La solicitud es demasiado grande."},{status:413});
    const payload=await request.json();
    const prompt=typeof payload.prompt==="string"?payload.prompt.trim():"";
    if(!prompt||prompt.length>500)return Response.json({error:"Describe una construcción de 1 a 500 caracteres."},{status:400});
    const mode=payload.mode==="local"?"local":"ai";
    let plan,warning=null,generation_mode="cloudflare_ai";
    if(mode==="local"){plan=localPlan(prompt);generation_mode="local";}
    else{
      try{plan=await generateAI(prompt,env);}
      catch(error){plan=localPlan(prompt);generation_mode="local_fallback";warning="El modelo IA no estuvo disponible; Voxelia creó un plano local para que no pierdas tu construcción. "+String(error?.message||error);}
    }
    return Response.json({...buildPacks({...plan,prompt}),warning,generation_mode,model:mode==="ai"?MODEL:null},{headers:{"Cache-Control":"no-store"}});
  }catch(error){return Response.json({error:String(error?.message||"Error interno de Voxelia.")},{status:400});}
}
