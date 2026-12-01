#!/usr/bin/env python3
"""Gera as cenas com IA num pod de GPU (ComfyUI): imagem (Qwen-Image-Edit 2509) + movimento (Wan 2.2 I2V).

Uso: python3 gpu_cenas.py roteiros/001-salmo-23.json https://<pod>-8188.proxy.runpod.net [imagens|videos|tudo] [ids...]

Lê roteiro["cenas_ia"]: cada cena tem "id", "refs" (nomes em personagens/), "imagem" (prompt da cena),
"movimento" (prompt do Wan) e "frames" (65 = 4 s, 81 = 5 s, 97 = 6 s, a 16 fps).
Salva em cenas/<roteiro-id>/<cena>.png e cenas/<roteiro-id>/<cena>/NNN.png (quadros do vídeo).
"""
import json, os, sys, time, urllib.request, uuid
from PIL import Image

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
UA = {"User-Agent": "curl/8.5.0"}
IW, IH = 768, 1344          # imagem da cena (9:16, ~1 MP, bom para o Qwen)
VW, VH = 720, 1280          # vídeo do Wan

def req(url, data=None, ctype="application/json"):
    h = dict(UA);
    if data is not None: h["content-type"] = ctype
    return urllib.request.urlopen(urllib.request.Request(url, data, h), timeout=300).read()

def upload(U, path, nome):
    b = "----x" + uuid.uuid4().hex
    corpo = (f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{nome}\"\r\nContent-Type: image/png\r\n\r\n").encode() + \
            open(path, "rb").read() + f"\r\n--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--{b}--\r\n".encode()
    return json.loads(req(U + "/upload/image", corpo, f"multipart/form-data; boundary={b}"))["name"]

def rodar(U, prompt, rotulo):
    pid = json.loads(req(U + "/prompt", json.dumps({"prompt": prompt}).encode()))["prompt_id"]; t = time.time()
    while True:
        time.sleep(5); h = json.loads(req(U + f"/history/{pid}"))
        if pid in h:
            st = h[pid]["status"]
            if st.get("status_str") != "success": raise SystemExit(f"{rotulo} falhou: {json.dumps(st)[:1500]}")
            print(f"{rotulo}: {time.time() - t:.0f}s", flush=True); return h[pid]["outputs"]

def baixar(U, outputs, destino_fn):
    n = 0
    for no in outputs.values():
        for im in no.get("images", []):
            q = f"filename={im['filename']}&subfolder={im.get('subfolder','')}&type={im.get('type','output')}"
            open(destino_fn(n), "wb").write(req(U + "/view?" + q)); n += 1
    return n

def wf_imagem(refs, texto, seed, prefixo):
    p = {"1": {"class_type": "UNETLoader", "inputs": {"unet_name": "qwen_image_edit_2509_fp8_e4m3fn.safetensors", "weight_dtype": "default"}},
         "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_2.5_vl_7b_fp8_scaled.safetensors", "type": "qwen_image", "device": "default"}},
         "3": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
         "4": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": "Qwen-Image-Edit-2509-Lightning-4steps-V1.0-bf16.safetensors", "strength_model": 1.0}},
         "5": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["4", 0], "shift": 3.0}},
         "8": {"class_type": "EmptySD3LatentImage", "inputs": {"width": IW, "height": IH, "batch_size": 1}},
         "9": {"class_type": "KSampler", "inputs": {"model": ["5", 0], "seed": seed, "steps": 4, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple",
                                                   "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["8", 0], "denoise": 1.0}},
         "10": {"class_type": "VAEDecode", "inputs": {"samples": ["9", 0], "vae": ["3", 0]}},
         "11": {"class_type": "SaveImage", "inputs": {"images": ["10", 0], "filename_prefix": prefixo}}}
    pos = {"clip": ["2", 0], "vae": ["3", 0], "prompt": texto}; neg = {"clip": ["2", 0], "vae": ["3", 0], "prompt": ""}
    for i, r in enumerate(refs[:3]):
        p[f"20{i}"] = {"class_type": "LoadImage", "inputs": {"image": r}}
        pos[f"image{i+1}"] = [f"20{i}", 0]; neg[f"image{i+1}"] = [f"20{i}", 0]
    p["6"] = {"class_type": "TextEncodeQwenImageEditPlus", "inputs": pos}
    p["7"] = {"class_type": "TextEncodeQwenImageEditPlus", "inputs": neg}
    return p

NEG_WAN = ("色调艳丽，过曝，静态，细节模糊不清，字幕，整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，画得不好的脸部，"
           "畸形的，毁容的，形态畸形的肢体，手指融合，杂乱的背景，三条腿, morphing, deformed face, extra limbs, text, watermark, logo, camera shake, flicker")

def wf_video(img, texto, frames, seed, prefixo):
    return {"1": {"class_type": "UNETLoader", "inputs": {"unet_name": "wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors", "weight_dtype": "default"}},
            "2": {"class_type": "UNETLoader", "inputs": {"unet_name": "wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors", "weight_dtype": "default"}},
            "3": {"class_type": "CLIPLoader", "inputs": {"clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "type": "wan", "device": "default"}},
            "4": {"class_type": "VAELoader", "inputs": {"vae_name": "wan_2.1_vae.safetensors"}},
            "5": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": "wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors", "strength_model": 1.0}},
            "6": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["2", 0], "lora_name": "wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors", "strength_model": 1.0}},
            "7": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["5", 0], "shift": 5.0}},
            "8": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["6", 0], "shift": 5.0}},
            "9": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": texto}},
            "10": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": NEG_WAN}},
            "11": {"class_type": "LoadImage", "inputs": {"image": img}},
            "12": {"class_type": "WanImageToVideo", "inputs": {"positive": ["9", 0], "negative": ["10", 0], "vae": ["4", 0], "start_image": ["11", 0],
                                                               "width": VW, "height": VH, "length": frames, "batch_size": 1}},
            "13": {"class_type": "KSamplerAdvanced", "inputs": {"model": ["7", 0], "add_noise": "enable", "noise_seed": seed, "steps": 4, "cfg": 1.0, "sampler_name": "euler",
                                                                "scheduler": "simple", "positive": ["12", 0], "negative": ["12", 1], "latent_image": ["12", 2],
                                                                "start_at_step": 0, "end_at_step": 2, "return_with_leftover_noise": "enable"}},
            "14": {"class_type": "KSamplerAdvanced", "inputs": {"model": ["8", 0], "add_noise": "disable", "noise_seed": seed, "steps": 4, "cfg": 1.0, "sampler_name": "euler",
                                                                "scheduler": "simple", "positive": ["12", 0], "negative": ["12", 1], "latent_image": ["13", 0],
                                                                "start_at_step": 2, "end_at_step": 10000, "return_with_leftover_noise": "disable"}},
            "15": {"class_type": "VAEDecode", "inputs": {"samples": ["14", 0], "vae": ["4", 0]}},
            "16": {"class_type": "SaveImage", "inputs": {"images": ["15", 0], "filename_prefix": prefixo}}}

def main(roteiro, U, modo="tudo", ids=()):
    rot = json.load(open(roteiro, encoding="utf-8")); pasta = os.path.join(RAIZ, "cenas", rot["id"]); os.makedirs(pasta, exist_ok=True)
    cenas = [c for c in rot["cenas_ia"] if not ids or c["id"] in ids]
    if modo in ("imagens", "tudo"):
        enviados = {}
        for c in cenas:
            refs = []
            for r in c["refs"]:
                if r not in enviados: enviados[r] = upload(U, os.path.join(RAIZ, "personagens", r, "fundo_branco.png"), f"ref_{r}.png")
                refs.append(enviados[r])
            out = rodar(U, wf_imagem(refs, c["imagem"], c.get("seed", 42), f"{rot['id']}_{c['id']}"), f"imagem {c['id']}")
            baixar(U, out, lambda n, c=c: os.path.join(pasta, f"{c['id']}.png"))
    if modo in ("videos", "tudo"):
        for c in cenas:
            src = os.path.join(pasta, f"{c['id']}.png")
            im = Image.open(src).convert("RGB").resize((VW, VH), Image.LANCZOS); tmp = src + ".720.png"; im.save(tmp)
            nome = upload(U, tmp, f"{rot['id']}_{c['id']}_720.png")
            out = rodar(U, wf_video(nome, c["movimento"], c["frames"], c.get("seed", 7), f"{rot['id']}_{c['id']}_v"), f"vídeo {c['id']}")
            d = os.path.join(pasta, c["id"]); os.makedirs(d, exist_ok=True)
            print(" quadros:", baixar(U, out, lambda n, d=d: os.path.join(d, f"{n:03d}.png")))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2].rstrip("/"), *(sys.argv[3:4] or ["tudo"]), ids=tuple(sys.argv[4:]))
