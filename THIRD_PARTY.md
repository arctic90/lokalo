# Third-party assets

* Fonts in `generator/vendor/fonts/`: Alfa Slab One, Bodoni Moda, Caprasimo, Cormorant Garamond, DM Mono, Limelight, Marcellus, Saira, Tilt Neon. SIL Open Font License 1.1 (self-hosted subsets from Fontsource).
* GSAP and ScrollTrigger (GreenSock) 3.12.5 are **not** included in this repository. The generated pages load them from the jsDelivr CDN (`https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/`), under the GreenSock "no charge" standard license: https://gsap.com/standard-license/ . To self-host, download them from there and change `GSAP_CDN` in `generator/build.py`.
* Lenis (darkroom.engineering), MIT.
