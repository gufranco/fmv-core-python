## [1.6.1](https://github.com/gufranco/fmv-core-python/compare/v1.6.0...v1.6.1) (2027-01-01)


### Bug Fixes

* **ffmpeg:** measure films that start late ([3d79947](https://github.com/gufranco/fmv-core-python/commit/3d799476bec2e44778309cbfeb2d149745b22465))

# [1.6.0](https://github.com/gufranco/fmv-core-python/compare/v1.5.0...v1.6.0) (2026-12-31)


### Features

* add the contract every player is held to ([42cff8a](https://github.com/gufranco/fmv-core-python/commit/42cff8a24c97466cd0fb8891f424a5cc0fe7fab8))
* **contract:** name the Neo Geo bank switch ([a61d44e](https://github.com/gufranco/fmv-core-python/commit/a61d44edfde114ae2ea19d219d34e034807e045f))
* **contract:** name the Sega region and build ([0ef48a8](https://github.com/gufranco/fmv-core-python/commit/0ef48a890fb746aebf0721c5ea48d3f29bb59ada))

# [1.5.0](https://github.com/gufranco/fmv-core-python/compare/v1.4.1...v1.5.0) (2026-12-30)


### Bug Fixes

* **ffmpeg:** read shape, matrix and rotation ([ec21db1](https://github.com/gufranco/fmv-core-python/commit/ec21db1a8f348aaf1402dba196dd0df7e94bf1fc))
* **hook:** keep the commit's index from checks ([efe7a2b](https://github.com/gufranco/fmv-core-python/commit/efe7a2bfc393ee187f81caf69bd20f6e2725a0b9))
* **source:** ask for one steady field order ([5840b78](https://github.com/gufranco/fmv-core-python/commit/5840b785791e3fe35d06320bc7f39ba0ba554626))


### Features

* **dots:** draw tiles by their blurred look ([d8815f6](https://github.com/gufranco/fmv-core-python/commit/d8815f66407b5b2082edcca49be17a6a2141ec86))
* **sound:** read sound at the exact chip rate ([d6245c3](https://github.com/gufranco/fmv-core-python/commit/d6245c3e9fefadf53f33c9e56312a1cfd79a5e09))
* **stages:** exact colours and deinterlacing ([d89e16c](https://github.com/gufranco/fmv-core-python/commit/d89e16ce79c3dd0a9e781b830d28f9b03098dc7f))
* **traits:** read what a source brings once ([9bad867](https://github.com/gufranco/fmv-core-python/commit/9bad86723d8011a9f0a537fb8fd59707060f2adc))


### Performance Improvements

* **dots:** carry the blur between moves ([6303d62](https://github.com/gufranco/fmv-core-python/commit/6303d62d6956da0c80068a4bab41e1f4c5a13bdd))

## [1.4.1](https://github.com/gufranco/fmv-core-python/compare/v1.4.0...v1.4.1) (2026-11-02)


### Bug Fixes

* **video:** even enlargement, measured drift ([0254b56](https://github.com/gufranco/fmv-core-python/commit/0254b5669d7ae87412ffb10c8ce453c9f377b407))

# [1.4.0](https://github.com/gufranco/fmv-core-python/compare/v1.3.0...v1.4.0) (2026-11-02)


### Features

* **video:** near-lossless preview video ([9556081](https://github.com/gufranco/fmv-core-python/commit/95560815334daf3351db7e43faf089e01e7b49ec))

# [1.3.0](https://github.com/gufranco/fmv-core-python/compare/v1.2.0...v1.3.0) (2026-11-02)


### Features

* **dither:** draw sixteen pattern picks ([3e9f41c](https://github.com/gufranco/fmv-core-python/commit/3e9f41c38af929200a9dabb28c7e140c54655d50))

# [1.2.0](https://github.com/gufranco/fmv-core-python/compare/v1.1.0...v1.2.0) (2026-11-02)


### Features

* **dither:** add pattern dither and linear blur ([06e7bc2](https://github.com/gufranco/fmv-core-python/commit/06e7bc2fd468431d1aa6e6a21d2b0fb80c25cda4))

# [1.1.0](https://github.com/gufranco/fmv-core-python/compare/v1.0.0...v1.1.0) (2026-10-30)


### Features

* **condition:** shape audio before quantising ([cfbcb45](https://github.com/gufranco/fmv-core-python/commit/cfbcb45644fd7cfc04b4a2b95757dfdb43f28e15))

# 1.0.0 (2026-10-23)


### Bug Fixes

* **colour:** blur the error in linear light ([b3dcaa8](https://github.com/gufranco/fmv-core-python/commit/b3dcaa830950913f9de579c65e66f0121aefe84a))
* convert to oklab in float64 ([d54e524](https://github.com/gufranco/fmv-core-python/commit/d54e524333b61ba181160fc1f4ccc788c07acb44))
* ship the typing marker ([a270b24](https://github.com/gufranco/fmv-core-python/commit/a270b24f0614071ebb23addcb181a681952e8b69))


### Features

* **dither:** mix only a pair that brackets ([c87cc1e](https://github.com/gufranco/fmv-core-python/commit/c87cc1e43a581a0358d009864247fdb5057b551a))
* find bars and interlacing in the core ([cb51eaf](https://github.com/gufranco/fmv-core-python/commit/cb51eaf324ae8d3e26f878a066ba5383630d5b07))
* follow calls to static functions ([98b60dc](https://github.com/gufranco/fmv-core-python/commit/98b60dc212e7a6a2d5816eefea957c0524e10b32))
* **font:** share the menu colours with the art ([4315056](https://github.com/gufranco/fmv-core-python/commit/431505689e7592905e0b64c70e876d48bd003c6a))
* hold buttons during a headless run ([1eaeda7](https://github.com/gufranco/fmv-core-python/commit/1eaeda7ae00cb90b5a992925bcf36400e99481d6))
* keep a core's saves apart from its bios ([a11755e](https://github.com/gufranco/fmv-core-python/commit/a11755e8f3888e6eebae02a0598eafc364a9a50f))
* read 68000 objdump for the timing walk ([588e9ce](https://github.com/gufranco/fmv-core-python/commit/588e9ce4d5ce8babdf9345269eb40941edaed401))
* run libretro cores headless ([8938bc6](https://github.com/gufranco/fmv-core-python/commit/8938bc6ce842386e831999dca8622eab4d91a7ac))
* share bundle copying and guide rendering ([7d1a9d3](https://github.com/gufranco/fmv-core-python/commit/7d1a9d3618361d52b218c8a1e177197780946bb7))
* share capture alignment and lag ([f339156](https://github.com/gufranco/fmv-core-python/commit/f33915675d4bd58ef2b5b10f0faf7f5ee872d9be))
* share film identity checks and fetch ([3653db4](https://github.com/gufranco/fmv-core-python/commit/3653db4bf97baa09270dd5dd069ab4ec80e370bc))
* share subtitle parsing and the family font ([9710782](https://github.com/gufranco/fmv-core-python/commit/97107822fcce8eb454201c0bf1be781ad1410ef6))
* share the command-line value checks ([b35b210](https://github.com/gufranco/fmv-core-python/commit/b35b21051263fa2f446f3eb280ad90491d67529b))
* share the ffmpeg decode path ([fa64754](https://github.com/gufranco/fmv-core-python/commit/fa64754f60f6f8d13b4695586ac5b5dfca78c63d))
* share the first-fit ladder search ([6e736ba](https://github.com/gufranco/fmv-core-python/commit/6e736bab75c08b27143e3b3edee96aadf6771aed))
* share the oklab picture errors ([7a3387e](https://github.com/gufranco/fmv-core-python/commit/7a3387e3b8ddcbcc74b9fe7720654806aa0c1900))
* share the ordered palette dither ([4601ef9](https://github.com/gufranco/fmv-core-python/commit/4601ef9676fa56f2320e05224758355234d6c2d8))
* share the pre-commit body ([557682d](https://github.com/gufranco/fmv-core-python/commit/557682d1ef0a17178730aeff6c47b0f1e4418a5f))
* share the synthetic regression clip ([4a964f8](https://github.com/gufranco/fmv-core-python/commit/4a964f89f8192f5b7f10fec93d1658a3c1533a01))
* share the test helpers ([52cf5c5](https://github.com/gufranco/fmv-core-python/commit/52cf5c54a8f6de2392f834a6bfefa345fb5fbaeb))
* share the write-timing walk ([c71f72e](https://github.com/gufranco/fmv-core-python/commit/c71f72e4fa0bcb779e01d17bc940b7faf1b832cc))
* tell whether a source has a soundtrack ([591a05d](https://github.com/gufranco/fmv-core-python/commit/591a05dc70de3f1351197f372165bd375bb6ac74))

# Releases

Generated from commit subjects by semantic-release, one entry per
version. What the project tried and rejected is in
[CHANGELOG.md](CHANGELOG.md); this file is only the version history.

<!-- version list -->
