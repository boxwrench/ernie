#!/usr/bin/env bash
# Re-creates lib/three and lib/gsap from jsDelivr at pinned versions and records sha256 in lib/VERSIONS.txt.
set -euo pipefail
cd "$(dirname "$0")/.."
T=three@0.170.0; G=gsap@3.12.5; CDN=https://cdn.jsdelivr.net/npm
files=(
  "$T/build/three.module.js lib/three/three.module.js"
  "$T/examples/jsm/objects/Sky.js lib/three/addons/objects/Sky.js"
  "$T/examples/jsm/objects/Water.js lib/three/addons/objects/Water.js"
  "$T/examples/jsm/postprocessing/EffectComposer.js lib/three/addons/postprocessing/EffectComposer.js"
  "$T/examples/jsm/postprocessing/RenderPass.js lib/three/addons/postprocessing/RenderPass.js"
  "$T/examples/jsm/postprocessing/ShaderPass.js lib/three/addons/postprocessing/ShaderPass.js"
  "$T/examples/jsm/postprocessing/UnrealBloomPass.js lib/three/addons/postprocessing/UnrealBloomPass.js"
  "$T/examples/jsm/postprocessing/OutputPass.js lib/three/addons/postprocessing/OutputPass.js"
  "$T/examples/jsm/postprocessing/MaskPass.js lib/three/addons/postprocessing/MaskPass.js"
  "$T/examples/jsm/postprocessing/Pass.js lib/three/addons/postprocessing/Pass.js"
  "$T/examples/jsm/shaders/CopyShader.js lib/three/addons/shaders/CopyShader.js"
  "$T/examples/jsm/shaders/LuminosityHighPassShader.js lib/three/addons/shaders/LuminosityHighPassShader.js"
  "$T/examples/jsm/shaders/OutputShader.js lib/three/addons/shaders/OutputShader.js"
  "$T/examples/jsm/shaders/VignetteShader.js lib/three/addons/shaders/VignetteShader.js"
  "$T/examples/jsm/shaders/FilmShader.js lib/three/addons/shaders/FilmShader.js"
  "$T/examples/jsm/math/SimplexNoise.js lib/three/addons/math/SimplexNoise.js"
  "$T/examples/jsm/math/ImprovedNoise.js lib/three/addons/math/ImprovedNoise.js"
  "$T/examples/jsm/utils/BufferGeometryUtils.js lib/three/addons/utils/BufferGeometryUtils.js"
  "$T/examples/jsm/controls/OrbitControls.js lib/three/addons/controls/OrbitControls.js"
  "gh:mrdoob/three.js@r170/examples/textures/waternormals.jpg lib/three/textures/waternormals.jpg"
  "$G/index.js lib/gsap/index.js"
  "$G/gsap-core.js lib/gsap/gsap-core.js"
  "$G/CSSPlugin.js lib/gsap/CSSPlugin.js"
)
mkdir -p lib; : > lib/VERSIONS.txt
for f in "${files[@]}"; do set -- $f; mkdir -p "$(dirname "$2")"
  case $1 in gh:*) url="https://cdn.jsdelivr.net/gh/${1#gh:}";; *) url="$CDN/$1";; esac
  curl -sfL --retry 3 "$url" -o "$2"; echo "$(sha256sum "$2" | cut -c1-64)  $2  <- $url" >> lib/VERSIONS.txt; done
echo "fetched ${#files[@]} files"
