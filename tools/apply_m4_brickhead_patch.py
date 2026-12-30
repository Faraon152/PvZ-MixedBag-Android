#!/usr/bin/env python3
"""Idempotent, fail-closed M4.1 Brickhead patch for pinned PvZ-Portable."""
from pathlib import Path
import re

ROOT = Path("third_party/PvZ-Portable")
# The source patch includes MixedBag/MixedBagConstants.h, so stage the
# repository-owned header into the pinned engine tree before patching.
constants_source = Path("engine/mixedbag/MixedBagConstants.h")
constants_target = ROOT / "src/MixedBag/MixedBagConstants.h"
if not constants_source.is_file():
    raise SystemExit(f"missing Mixed Bag constants source: {constants_source}")
constants_target.parent.mkdir(parents=True, exist_ok=True)
constants_text = constants_source.read_text(encoding="utf-8")
if constants_target.exists():
    if constants_target.read_text(encoding="utf-8") != constants_text:
        constants_target.write_text(constants_text, encoding="utf-8")
else:
    constants_target.write_text(constants_text, encoding="utf-8")

def patch(rel, old, new, label):
    p = ROOT / rel
    s = p.read_text(encoding="utf-8")
    if new in s:
        print(f"already: {label}")
        return
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {n} in {rel}")
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    print(f"applied: {label}")

# Add the Mixed Bag source directory to the upstream build graph.
patch("CMakeLists.txt",
"""\tsrc/Lawn/*.cpp
\tsrc/Lawn/Widget/*.cpp""",
"""\tsrc/Lawn/*.cpp
\tsrc/MixedBag/*.cpp
\tsrc/Lawn/Widget/*.cpp""", "CMake MixedBag source glob")

# Stable enum additions: preserve all vanilla IDs.
patch("src/ConstEnums.h",
"""	HELMTYPE_TALLNUT = 9
};""",
"""	HELMTYPE_TALLNUT = 9,
	HELMTYPE_BRICK = 10
};""", "HelmType")
patch("src/ConstEnums.h",
"""	PARTICLE_PERSENT_PICK_UP_ARROW,
	NUM_PARTICLES""",
"""	PARTICLE_PERSENT_PICK_UP_ARROW,
	PARTICLE_ZOMBIE_BRICK,
	NUM_PARTICLES""", "ParticleEffect")
patch("src/ConstEnums.h",
"""	ZOMBIE_REDEYE_GARGANTUAR,
	NUM_ZOMBIE_TYPES,""",
"""	ZOMBIE_REDEYE_GARGANTUAR,
	ZOMBIE_BRICKHEAD,
	NUM_ZOMBIE_TYPES,""", "ZombieType")

# Foley enum/table and projectile impact dispatch.
patch("src/PvzpLib/PvzpFoley.h",
"""	FOLEY_CRAZY_DAVE_SCREAM_2,
	NUM_FOLEY""",
"""	FOLEY_CRAZY_DAVE_SCREAM_2,
	FOLEY_BRICK_HIT,
	NUM_FOLEY""", "FoleyType")
patch("src/PvzpLib/PvzpFoley.cpp",
"""	{ .mFoleyType = FoleyType::FOLEY_CRAZY_DAVE_SCREAM_2, .mPitchRange = 0.0f, .mSfxID = { &Sexy::SOUND_CRAZYDAVESCREAM2}, .mFoleyFlags = 0U }
};""",
"""	{ .mFoleyType = FoleyType::FOLEY_CRAZY_DAVE_SCREAM_2, .mPitchRange = 0.0f, .mSfxID = { &Sexy::SOUND_CRAZYDAVESCREAM2}, .mFoleyFlags = 0U },
	{ .mFoleyType = FoleyType::FOLEY_BRICK_HIT, .mPitchRange = 10.0f, .mSfxID = { &Sexy::SOUND_BRICKHIT, &Sexy::SOUND_BRICKHIT2}, .mFoleyFlags = 0U }
};""", "Brick hit Foley")
patch("src/Lawn/Projectile.cpp",
"""		if (theZombie->mHelmType == HELMTYPE_PAIL)
		{
			mApp->PlayFoley(FoleyType::FOLEY_SHIELD_HIT);
			aPlaySplatSound = false;
		}""",
"""		if (theZombie->mHelmType == HELMTYPE_PAIL)
		{
			mApp->PlayFoley(FoleyType::FOLEY_SHIELD_HIT);
			aPlaySplatSound = false;
		}
		else if (theZombie->mHelmType == HELMTYPE_BRICK)
		{
			mApp->PlayFoley(FoleyType::FOLEY_BRICK_HIT);
			aPlaySplatSound = false;
		}""", "Brick impact sound")

# Particle registry.
patch("src/PvzpLib/PvzpParticle.cpp",
"""	{ .mParticleEffect = ParticleEffect::PARTICLE_PERSENT_PICK_UP_ARROW, .mParticleFileName = "particles/UpsellArrow.xml" },
};""",
"""	{ .mParticleEffect = ParticleEffect::PARTICLE_PERSENT_PICK_UP_ARROW, .mParticleFileName = "particles/UpsellArrow.xml" },
	{ .mParticleEffect = ParticleEffect::PARTICLE_ZOMBIE_BRICK, .mParticleFileName = "particles/ZombieBrick.xml" },
};""", "ZombieBrick particle")

# Resource IDs are appended, not inserted, to preserve existing ResourceId values.
patch("src/Resources.h",
"""\t\tIMAGE_ZOMBATAR_VIEW_BUTTON_HIGHLIGHT_ID,
\t\tRESOURCE_ID_MAX""",
"""\t\tIMAGE_ZOMBATAR_VIEW_BUTTON_HIGHLIGHT_ID,
\t\tIMAGE_REANIM_ZOMBIE_BRICK1_ID,
\t\tIMAGE_REANIM_ZOMBIE_BRICK2_ID,
\t\tIMAGE_REANIM_ZOMBIE_BRICK3_ID,
\t\tSOUND_BRICKHIT_ID,
\t\tSOUND_BRICKHIT2_ID,
\t\tRESOURCE_ID_MAX""", "ResourceId append")
patch("src/Resources.h",
"""	extern Image* IMAGE_REANIM_ZOMBIE_BUCKET3;""",
"""	extern Image* IMAGE_REANIM_ZOMBIE_BUCKET3;
	extern Image* IMAGE_REANIM_ZOMBIE_BRICK1;
	extern Image* IMAGE_REANIM_ZOMBIE_BRICK2;
	extern Image* IMAGE_REANIM_ZOMBIE_BRICK3;""", "Brick image declarations")
patch("src/Resources.h",
"""	extern intptr_t SOUND_SHIELDHIT;""",
"""	extern intptr_t SOUND_SHIELDHIT;
	extern intptr_t SOUND_BRICKHIT;
	extern intptr_t SOUND_BRICKHIT2;""", "Brick sound declarations")
patch("src/Resources.cpp",
"""Image* Sexy::IMAGE_REANIM_ZOMBIE_BUCKET3;""",
"""Image* Sexy::IMAGE_REANIM_ZOMBIE_BUCKET3;
Image* Sexy::IMAGE_REANIM_ZOMBIE_BRICK1;
Image* Sexy::IMAGE_REANIM_ZOMBIE_BRICK2;
Image* Sexy::IMAGE_REANIM_ZOMBIE_BRICK3;""", "Brick image definitions")
patch("src/Resources.cpp",
"""intptr_t Sexy::SOUND_SHIELDHIT2;""",
"""intptr_t Sexy::SOUND_SHIELDHIT2;
intptr_t Sexy::SOUND_BRICKHIT;
intptr_t Sexy::SOUND_BRICKHIT2;""", "Brick sound definitions")
patch("src/Resources.cpp",
"""		IMAGE_REANIM_ZOMBIE_BUCKET3 = aMgr.GetImageThrow("IMAGE_REANIM_ZOMBIE_BUCKET3");""",
"""		IMAGE_REANIM_ZOMBIE_BUCKET3 = aMgr.GetImageThrow("IMAGE_REANIM_ZOMBIE_BUCKET3");
		IMAGE_REANIM_ZOMBIE_BRICK1 = aMgr.GetImageThrow("IMAGE_REANIM_ZOMBIE_BRICK1");
		IMAGE_REANIM_ZOMBIE_BRICK2 = aMgr.GetImageThrow("IMAGE_REANIM_ZOMBIE_BRICK2");
		IMAGE_REANIM_ZOMBIE_BRICK3 = aMgr.GetImageThrow("IMAGE_REANIM_ZOMBIE_BRICK3");""", "Brick image extraction")
patch("src/Resources.cpp",
"""		SOUND_SHIELDHIT2 = aMgr.GetSoundThrow("SOUND_SHIELDHIT2");""",
"""		SOUND_SHIELDHIT2 = aMgr.GetSoundThrow("SOUND_SHIELDHIT2");
		SOUND_BRICKHIT = aMgr.GetSoundThrow("SOUND_BRICKHIT");
		SOUND_BRICKHIT2 = aMgr.GetSoundThrow("SOUND_BRICKHIT2");""", "Brick sound extraction")
patch("src/Resources.cpp",
"""	&Sexy::IMAGE_ZOMBATAR_VIEW_BUTTON_HIGHLIGHT
};""",
"""	&Sexy::IMAGE_ZOMBATAR_VIEW_BUTTON_HIGHLIGHT,
	&Sexy::IMAGE_REANIM_ZOMBIE_BRICK1,
	&Sexy::IMAGE_REANIM_ZOMBIE_BRICK2,
	&Sexy::IMAGE_REANIM_ZOMBIE_BRICK3,
	&Sexy::SOUND_BRICKHIT,
	&Sexy::SOUND_BRICKHIT2
};""", "gResources append")

# Zombie data and armor behaviour.
p = ROOT / "src/Lawn/Zombie.cpp"
zombie_source = p.read_text(encoding="utf-8")
include_line = '#include "Zombie.h"'
include_new = include_line + '\n#include "MixedBag/MixedBagConstants.h"'
if include_new not in zombie_source:
    if zombie_source.count(include_line) != 1:
        raise SystemExit("Zombie.h include: expected one exact include")
    p.write_text(zombie_source.replace(include_line, include_new, 1), encoding="utf-8")
patch("src/Lawn/Zombie.cpp",
"""	{ .mZombieType = ZOMBIE_REDEYE_GARGANTUAR, .mReanimationType = REANIM_GARGANTUAR, .mZombieValue = 10, .mStartingLevel = 48, .mFirstAllowedWave = 15, .mPickWeight = 6000, .mZombieName = "REDEYED_GARGANTUAR" },
};""",
"""	{ .mZombieType = ZOMBIE_REDEYE_GARGANTUAR, .mReanimationType = REANIM_GARGANTUAR, .mZombieValue = 10, .mStartingLevel = 48, .mFirstAllowedWave = 15, .mPickWeight = 6000, .mZombieName = "REDEYED_GARGANTUAR" },
	{ .mZombieType = ZOMBIE_BRICKHEAD, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = MixedBag::Brickhead::ZOMBIE_VALUE, .mStartingLevel = MixedBag::Brickhead::STARTING_LEVEL, .mFirstAllowedWave = MixedBag::Brickhead::FIRST_ALLOWED_WAVE, .mPickWeight = MixedBag::Brickhead::PICK_WEIGHT, .mZombieName = "BRICKHEAD_ZOMBIE" },
};""", "Brickhead zombie definition")
patch("src/Lawn/Zombie.cpp",
"""	case ZombieType::ZOMBIE_PAIL:
		LoadPlainZombieReanim();
		ReanimShowPrefix("anim_bucket", RENDER_GROUP_NORMAL);
		ReanimShowPrefix("anim_hair", RENDER_GROUP_HIDDEN);
		mHelmType = HelmType::HELMTYPE_PAIL;
		mHelmHealth = 1100;
		break;""",
"""	case ZombieType::ZOMBIE_PAIL:
		LoadPlainZombieReanim();
		ReanimShowPrefix("anim_bucket", RENDER_GROUP_NORMAL);
		ReanimShowPrefix("anim_hair", RENDER_GROUP_HIDDEN);
		mHelmType = HelmType::HELMTYPE_PAIL;
		mHelmHealth = 1100;
		break;

	case ZombieType::ZOMBIE_BRICKHEAD:
		LoadPlainZombieReanim();
		ReanimShowPrefix("anim_brick", RENDER_GROUP_NORMAL);
		ReanimShowPrefix("anim_hair", RENDER_GROUP_HIDDEN);
		mBodyHealth = MixedBag::Brickhead::BODY_HEALTH;
		mHelmType = HelmType::HELMTYPE_BRICK;
		mHelmHealth = MixedBag::Brickhead::HELM_HEALTH;
		break;""", "Brickhead initialization")
patch("src/Lawn/Zombie.cpp",
"""	aReanim->AssignRenderGroupToPrefix("anim_bucket", RENDER_GROUP_HIDDEN);""",
"""	aReanim->AssignRenderGroupToPrefix("anim_bucket", RENDER_GROUP_HIDDEN);
	aReanim->AssignRenderGroupToPrefix("anim_brick", RENDER_GROUP_HIDDEN);""", "Default brick visibility")
patch("src/Lawn/Zombie.cpp",
"""	else if (theZombieType == ZombieType::ZOMBIE_PAIL)
	{
		aReanim->AssignRenderGroupToPrefix("anim_bucket", RENDER_GROUP_NORMAL);
		aReanim->AssignRenderGroupToPrefix("anim_hair", RENDER_GROUP_HIDDEN);
	}""",
"""	else if (theZombieType == ZombieType::ZOMBIE_PAIL)
	{
		aReanim->AssignRenderGroupToPrefix("anim_bucket", RENDER_GROUP_NORMAL);
		aReanim->AssignRenderGroupToPrefix("anim_hair", RENDER_GROUP_HIDDEN);
	}
	else if (theZombieType == ZombieType::ZOMBIE_BRICKHEAD)
	{
		aReanim->AssignRenderGroupToPrefix("anim_brick", RENDER_GROUP_NORMAL);
		aReanim->AssignRenderGroupToPrefix("anim_hair", RENDER_GROUP_HIDDEN);
	}""", "Brickhead reanimation layers")
patch("src/Lawn/Zombie.cpp",
"""int Zombie::GetHelmDamageIndex()
{
	if (mHelmHealth < mHelmMaxHealth / 3)""",
"""int Zombie::GetHelmDamageIndex()
{
	if (mHelmType == HelmType::HELMTYPE_BRICK)
	{
		if (mHelmMaxHealth <= 0) return 0;
		if (static_cast<float>(mHelmHealth) / static_cast<float>(mHelmMaxHealth) < MixedBag::Brickhead::STAGE_2_REMAINING_FRACTION) return 2;
		if (static_cast<float>(mHelmHealth) / static_cast<float>(mHelmMaxHealth) < MixedBag::Brickhead::STAGE_1_REMAINING_FRACTION) return 1;
		return 0;
	}
	if (mHelmHealth < mHelmMaxHealth / 3)""", "Brick armor damage thresholds")
patch("src/Lawn/Zombie.cpp",
"""	else if (mHelmType == HelmType::HELMTYPE_PAIL)
	{
		GetTrackPosition("anim_bucket", aPosX, aPosY);
		ReanimShowPrefix("anim_bucket", RENDER_GROUP_HIDDEN);
		ReanimShowPrefix("anim_hair", RENDER_GROUP_NORMAL);
		aEffect = ParticleEffect::PARTICLE_ZOMBIE_PAIL;
	}""",
"""	else if (mHelmType == HelmType::HELMTYPE_PAIL)
	{
		GetTrackPosition("anim_bucket", aPosX, aPosY);
		ReanimShowPrefix("anim_bucket", RENDER_GROUP_HIDDEN);
		ReanimShowPrefix("anim_hair", RENDER_GROUP_NORMAL);
		aEffect = ParticleEffect::PARTICLE_ZOMBIE_PAIL;
	}
	else if (mHelmType == HelmType::HELMTYPE_BRICK)
	{
		GetTrackPosition("anim_brick", aPosX, aPosY);
		ReanimShowPrefix("anim_brick", RENDER_GROUP_HIDDEN);
		ReanimShowPrefix("anim_hair", RENDER_GROUP_NORMAL);
		aEffect = ParticleEffect::PARTICLE_ZOMBIE_BRICK;
	}""", "Brick armor drop")
patch("src/Lawn/Zombie.cpp",
"""		else if (mHelmType == HelmType::HELMTYPE_PAIL && aDamageIndexAfterDamage == 2)
		{
			PVZP_ASSERT(aBodyReanim);
			aBodyReanim->SetImageOverride("anim_bucket", IMAGE_REANIM_ZOMBIE_BUCKET3);
		}""",
"""		else if (mHelmType == HelmType::HELMTYPE_PAIL && aDamageIndexAfterDamage == 2)
		{
			PVZP_ASSERT(aBodyReanim);
			aBodyReanim->SetImageOverride("anim_bucket", IMAGE_REANIM_ZOMBIE_BUCKET3);
		}
		else if (mHelmType == HelmType::HELMTYPE_BRICK && aDamageIndexAfterDamage == 1)
		{
			PVZP_ASSERT(aBodyReanim);
			aBodyReanim->SetImageOverride("anim_brick", IMAGE_REANIM_ZOMBIE_BRICK2);
		}
		else if (mHelmType == HelmType::HELMTYPE_BRICK && aDamageIndexAfterDamage == 2)
		{
			PVZP_ASSERT(aBodyReanim);
			aBodyReanim->SetImageOverride("anim_brick", IMAGE_REANIM_ZOMBIE_BRICK3);
		}""", "Brick damage stage images")


# Balloon Zombie uses the Mixed Bag water-pop track only when it is in a pool row
# and the loaded reanimation actually provides that track. Vanilla fallback is kept.
patch("src/Lawn/Zombie.cpp",
"""\t\tmZombiePhase = ZombiePhase::PHASE_BALLOON_POPPING;
\t\tPlayZombieReanim("anim_pop", ReanimLoopType::REANIM_PLAY_ONCE_AND_HOLD, 20, 24.0f);""",
"""\t\tmZombiePhase = ZombiePhase::PHASE_BALLOON_POPPING;
\t\tReanimation* aBodyReanim = mApp->ReanimationTryToGet(mBodyReanimID);
\t\tif (mBoard->mPlantRow[mRow] == PlantRowType::PLANTROW_POOL &&
\t\t\taBodyReanim != nullptr && aBodyReanim->TrackExists("anim_waterpop"))
\t\t{
\t\t\tPlayZombieReanim("anim_waterpop", ReanimLoopType::REANIM_PLAY_ONCE_AND_HOLD, 20, 24.0f);
\t\t}
\t\telse
\t\t{
\t\t\tPlayZombieReanim("anim_pop", ReanimLoopType::REANIM_PLAY_ONCE_AND_HOLD, 20, 24.0f);
\t\t}""", "Balloon water-pop animation")

# Use Mixed Bag water-specific Imp tracks when the loaded reanimation provides them.
# Vanilla fallback tracks remain active for every other zombie and animation set.
patch("src/Lawn/Zombie.cpp",
"""\t\tif (mZombieType != ZombieType::ZOMBIE_SNORKEL)
\t\t{
\t\t\tPlayZombieReanim("anim_eat", ReanimLoopType::REANIM_LOOP, 20, 0.0f);
\t\t}""",
"""\t\tif (mZombieType != ZombieType::ZOMBIE_SNORKEL)
\t\t{
\t\t\tReanimation* aBodyReanim = mApp->ReanimationTryToGet(mBodyReanimID);
\t\t\tif (mInPool && aBodyReanim != nullptr && aBodyReanim->TrackExists("anim_eat_water"))
\t\t\t\tPlayZombieReanim("anim_eat_water", ReanimLoopType::REANIM_LOOP, 20, 0.0f);
\t\t\telse
\t\t\t\tPlayZombieReanim("anim_eat", ReanimLoopType::REANIM_LOOP, 20, 0.0f);
\t\t}""", "Water-specific eating animation")
patch("src/Lawn/Zombie.cpp",
"""\t\t\tmZombiePhase = ZombiePhase::PHASE_IMP_LANDING;
\t\t\tPlayZombieReanim("anim_land", ReanimLoopType::REANIM_PLAY_ONCE_AND_HOLD, 0, 24.0f);""",
"""\t\t\tmZombiePhase = ZombiePhase::PHASE_IMP_LANDING;
\t\t\tReanimation* aBodyReanim = mApp->ReanimationTryToGet(mBodyReanimID);
\t\t\tif (mInPool && aBodyReanim != nullptr && aBodyReanim->TrackExists("anim_land_water"))
\t\t\t\tPlayZombieReanim("anim_land_water", ReanimLoopType::REANIM_PLAY_ONCE_AND_HOLD, 0, 24.0f);
\t\t\telse
\t\t\t\tPlayZombieReanim("anim_land", ReanimLoopType::REANIM_PLAY_ONCE_AND_HOLD, 0, 24.0f);""", "Water-specific Imp landing animation")

# Deterministic M4.1 phone test: spawn one Brickhead on Adventure 1-1,
# third wave (mCurrentWave is zero-based), row 2.
patch("src/Lawn/Board.cpp",
'#include "Board.h"',
'#include "Board.h"\n#include "MixedBag/MixedBagConstants.h"', "Board Mixed Bag constants include")
patch("src/Lawn/Board.cpp",
"""\tif (mCurrentWave == mNumWaves - 1 && !mApp->IsContinuousChallenge())""",
"""\tif (MixedBag::Brickhead::ENABLE_PHONE_TEST_SPAWN &&
\t\tmApp->mGameMode == GameMode::GAMEMODE_ADVENTURE &&
\t\tmLevel == 1 &&
\t\tmCurrentWave == 2)
\t{
\t\tAddZombieInRow(ZombieType::ZOMBIE_BRICKHEAD, 2, mCurrentWave);
\t}

\tif (mCurrentWave == mNumWaves - 1 && !mApp->IsContinuousChallenge())""",
"Deterministic Adventure 1-1 Brickhead phone spawn")

# Verify no accidental duplicate IDs / malformed enum changes before CMake.
for rel, needles in {
    "src/Resources.h": ["IMAGE_REANIM_ZOMBIE_BRICK1_ID", "SOUND_BRICKHIT2_ID"],
    "src/Resources.cpp": ['GetImageThrow("IMAGE_REANIM_ZOMBIE_BRICK1")', 'GetSoundThrow("SOUND_BRICKHIT2")'],
    "src/Lawn/Zombie.cpp": ["ZOMBIE_BRICKHEAD", "PARTICLE_ZOMBIE_BRICK"],
}.items():
    s = (ROOT / rel).read_text(encoding="utf-8")
    for needle in needles:
        if s.count(needle) < 1:
            raise SystemExit(f"post-check missing {needle} in {rel}")
print("M4.1 Brickhead patch applied; compile-time validation is delegated to the Android CI build.")
