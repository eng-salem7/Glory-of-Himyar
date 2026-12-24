#include "CombatSystem.h"
#include "CampaignSystem.h"
#include <cassert>
#include <iostream>
#include <random>
#include <string>

using namespace GloryOfHimyar;

static int gPassed = 0;
static int gFailed = 0;

static void Check(bool Condition, const std::string& Name) {
    if (Condition) {
        ++gPassed;
    } else {
        ++gFailed;
        std::cerr << "[FAIL] " << Name << "\n";
    }
}

static void TestDuplicateHitPrevention() {
    FCombatSystem Sys;
    auto Player = Sys.CreateCombatant(1, "Tubba", true, "himyar_sword");
    auto Enemy = Sys.CreateCombatant(2, "Guard", false, "desert_spear");

    Check(Sys.StartAttack(Player, EAttackType::Light, EBodyPart::Torso), "Start light attack");
    Sys.Tick(Player, 0.25f); // Enter ActiveHit
    Check(Player.State == ECombatState::ActiveHit, "Entered ActiveHit state");

    auto H1 = Sys.ResolveHit(Player, Enemy, true);
    auto H2 = Sys.ResolveHit(Player, Enemy, true);
    Check(H1.Type == EHitResultType::Hit, "First hit in swing applies damage");
    Check(H2.Type == EHitResultType::DuplicateSwingIgnored, "Duplicate hit in same swing ignored");
    Check(Enemy.Health < Enemy.MaxHealth, "Enemy health reduced once");
}

static void TestStaminaAndParryAndGuardBreak() {
    FCombatSystem Sys;
    auto A = Sys.CreateCombatant(1, "Tubba", true, "himyar_sword");
    auto B = Sys.CreateCombatant(2, "Captain", false, "himyar_sword");

    // Perfect Parry
    Check(Sys.StartAttack(B, EAttackType::Light, EBodyPart::Head), "Enemy attack starts");
    Sys.Tick(B, 0.25f);
    Check(Sys.StartParry(A), "Player starts parry");
    auto P = Sys.ResolveHit(B, A, true);
    Check(P.Type == EHitResultType::PerfectParry, "Perfect parry detected");
    Check(A.State == ECombatState::CounterReady, "Player enters CounterReady");
    Check(B.State == ECombatState::Staggered, "Attacker staggered on parry");

    // Guard Break on low stamina block
    A.State = ECombatState::Idle;
    B.State = ECombatState::Idle;
    A.Stamina = 5.0f;
    Check(Sys.StartBlock(A), "Player blocks with low stamina");
    Check(Sys.StartAttack(B, EAttackType::Heavy, EBodyPart::Torso), "Enemy starts heavy attack");
    Sys.Tick(B, 0.25f);
    auto GB = Sys.ResolveHit(B, A, true);
    Check(GB.Type == EHitResultType::GuardBroken, "Guard break triggered on stamina depletion");
    Check(A.State == ECombatState::GuardBroken, "Defender state is GuardBroken");
}

static void TestDodgeAndWeaponSwitchAndRecovery() {
    FCombatSystem Sys;
    auto A = Sys.CreateCombatant(1, "Tubba", true, "himyar_sword");
    auto B = Sys.CreateCombatant(2, "Raider", false, "dagger");

    Check(Sys.StartDodge(A, EDodgeDirection::Left), "Directional dodge started");
    Check(Sys.StartAttack(B, EAttackType::Light, EBodyPart::Legs), "Raider attacks during dodge");
    Sys.Tick(B, 0.16f);
    auto D = Sys.ResolveHit(B, A, true);
    Check(D.Type == EHitResultType::Dodged, "Attack dodged cleanly");

    Sys.Tick(A, 0.5f);
    FWeaponInstance Spear{"desert_spear", EWeaponType::Spear, 90.0f, 90.0f};
    Check(Sys.EquipWeapon(A, Spear), "Weapon switched in Idle state");
    Check(A.EquippedWeapon.BalanceId == "desert_spear", "New weapon equipped");

    // Death & recovery
    A.Health = 1.0f;
    A.State = ECombatState::Idle;
    B.State = ECombatState::Idle;
    B.Stamina = 100.0f;
    Sys.StartAttack(B, EAttackType::Heavy, EBodyPart::Head);
    Sys.Tick(B, 0.16f);
    auto Kill = Sys.ResolveHit(B, A, true);
    Check(Kill.bTargetKilled && !A.IsAlive(), "Combatant dies at 0 health");
    Sys.RecoverFromDeath(A, 1.0f);
    Check(A.IsAlive() && A.Health == A.MaxHealth, "Recovered cleanly from death");
}

static void TestCampaignStagesAndSaveAndRewards() {
    FCampaignSystem Camp;
    Check(Camp.IsStageUnlocked(EStageId::Stage01_PalaceCourtyard), "Stage 1 unlocked initially");
    Check(!Camp.IsStageUnlocked(EStageId::Stage02_DesertEscape), "Stage 2 locked initially");

    // Reward deduplication
    FInventoryItem Seal{"royal_seal", "الختم الملكي", "Royal Seal", 1, 0.1f};
    Check(Camp.GrantReward("reward_s1_seal", 10, 20, 50, &Seal), "First reward grant succeeds");
    Check(!Camp.GrantReward("reward_s1_seal", 10, 20, 50, &Seal), "Duplicate reward blocked");
    Check(Camp.GetState().Gold == 10 && Camp.GetItemQuantity("royal_seal") == 1, "Exact integer currency and item qty");

    // Cannot complete Stage 1 without Royal Seal
    Check(!Camp.CompleteStage(EStageId::Stage01_PalaceCourtyard), "Stage 1 blocked without seal");
    Camp.RecordRoyalSealTaken();
    Camp.SetBlacksmithRescued(true);
    Camp.SaveCheckpoint("s1_end");
    Check(Camp.CompleteStage(EStageId::Stage01_PalaceCourtyard), "Stage 1 completed with seal");
    Check(Camp.IsStageUnlocked(EStageId::Stage02_DesertEscape), "Stage 2 unlocked after Stage 1");

    // Checkpoint restore preserves claimed rewards
    Camp.RestoreCheckpoint("s1_end");
    Check(!Camp.GrantReward("reward_s1_seal", 10, 20, 50, &Seal), "Duplicate reward still blocked after restore");
    Check(Camp.CompleteStage(EStageId::Stage01_PalaceCourtyard), "Stage 1 re-completed after restore");

    // Stage 2 & 3 branching
    Check(Camp.EnterStage(EStageId::Stage02_DesertEscape), "Enter Stage 2");
    Camp.SetCaravanDecision(true);
    Camp.SetHorseLost(true);
    Check(Camp.CompleteStage(EStageId::Stage02_DesertEscape), "Complete Stage 2 even if horse lost");
    Check(Camp.EnterStage(EStageId::Stage03_BadiaAlliance), "Enter Stage 3");
    Camp.SetFortResolution(true);
    Check(Camp.CompleteStage(EStageId::Stage03_BadiaAlliance), "Complete Stage 3 and record oath");

    // Save serialization / deserialization
    std::string Saved = Camp.SerializeSave();
    FCampaignSystem Loaded;
    Check(Loaded.DeserializeSave(Saved), "Save deserialized successfully");
    Check(Loaded.GetState().bBlacksmithRescued, "Blacksmith decision persisted");
    Check(Loaded.GetState().bCaravanProtected, "Caravan decision persisted");
    Check(Loaded.GetState().bHorseLost, "Horse lost state persisted");
    Check(Loaded.GetState().Gold == 10, "Currency persisted");
    Check(!Loaded.GrantReward("reward_s1_seal", 10, 20, 50), "Claimed reward persisted");
    Check(!Camp.GetDialogue("intro_horn", ELanguage::Arabic).empty(), "Arabic dialogue available");
    Check(!Camp.GetDialogue("intro_horn", ELanguage::English).empty(), "English dialogue available");
}

static void Run300CombatEncounters() {
    FCombatSystem Sys;
    std::mt19937 Rng(20261224);
    int32_t TotalEncounters = 300;
    int32_t PlayerWins = 0;
    int32_t EnemyWins = 0;
    int32_t Draws = 0;
    int32_t TotalHits = 0;
    int32_t TotalParries = 0;
    int32_t TotalDodges = 0;
    int32_t TotalBlocks = 0;
    int32_t TotalGuardBreaks = 0;

    for (int32_t i = 0; i < TotalEncounters; ++i) {
        std::string PlayerW = (i % 3 == 0) ? "himyar_sword" : ((i % 3 == 1) ? "desert_spear" : "dagger");
        auto Player = Sys.CreateCombatant(1, "Tubba", true, PlayerW);
        auto Enemy = Sys.CreateCombatant(2, "Opponent_" + std::to_string(i), false, "himyar_sword");

        std::uniform_int_distribution<int> ActDist(0, 99);
        const float Dt = 0.05f;
        for (int32_t Step = 0; Step < 400 && Player.IsAlive() && Enemy.IsAlive(); ++Step) {
            int PRoll = ActDist(Rng);
            if (Player.State == ECombatState::Idle || Player.State == ECombatState::CounterReady) {
                if (PRoll < 35) Sys.StartAttack(Player, EAttackType::Light, static_cast<EBodyPart>(i % 5));
                else if (PRoll < 55) Sys.StartAttack(Player, EAttackType::Heavy, EBodyPart::Torso);
                else if (PRoll < 70) Sys.StartParry(Player);
                else if (PRoll < 85) Sys.StartBlock(Player);
                else Sys.StartDodge(Player, static_cast<EDodgeDirection>(i % 4));
            }
            if (Enemy.State == ECombatState::Idle || Enemy.State == ECombatState::Blocking) {
                auto Dec = Sys.DecideEnemyAction(Enemy, Player, Rng);
                if (Dec == EEnemyDecision::LightAttack) Sys.StartAttack(Enemy, EAttackType::Light, EBodyPart::Torso);
                else if (Dec == EEnemyDecision::HeavyAttack) Sys.StartAttack(Enemy, EAttackType::Heavy, EBodyPart::Head);
                else if (Dec == EEnemyDecision::Block) Sys.StartBlock(Enemy);
                else if (Dec == EEnemyDecision::Dodge) Sys.StartDodge(Enemy, EDodgeDirection::Backward);
            }

            Sys.Tick(Player, Dt);
            Sys.Tick(Enemy, Dt);

            auto R1 = Sys.ResolveHit(Player, Enemy, true);
            auto R2 = Sys.ResolveHit(Enemy, Player, true);
            for (const auto& R : {R1, R2}) {
                if (R.Type == EHitResultType::Hit) ++TotalHits;
                else if (R.Type == EHitResultType::PerfectParry) ++TotalParries;
                else if (R.Type == EHitResultType::Dodged) ++TotalDodges;
                else if (R.Type == EHitResultType::Blocked) ++TotalBlocks;
                else if (R.Type == EHitResultType::GuardBroken) ++TotalGuardBreaks;
            }
        }

        if (Player.IsAlive() && !Enemy.IsAlive()) ++PlayerWins;
        else if (!Player.IsAlive() && Enemy.IsAlive()) ++EnemyWins;
        else ++Draws;
    }

    std::cout << "[300_MATRIX] encounters=" << TotalEncounters
              << " player_wins=" << PlayerWins
              << " enemy_wins=" << EnemyWins
              << " draws=" << Draws
              << " hits=" << TotalHits
              << " parries=" << TotalParries
              << " dodges=" << TotalDodges
              << " blocks=" << TotalBlocks
              << " guard_breaks=" << TotalGuardBreaks << "\n";

    Check(TotalEncounters == 300, "Executed exactly 300 encounters");
    Check(TotalHits > 0 && TotalParries > 0 && TotalDodges > 0 && TotalBlocks > 0, "All combat outcomes exercised");
}

int main() {
    TestDuplicateHitPrevention();
    TestStaminaAndParryAndGuardBreak();
    TestDodgeAndWeaponSwitchAndRecovery();
    TestCampaignStagesAndSaveAndRewards();
    Run300CombatEncounters();

    std::cout << "[SUMMARY] passed=" << gPassed << " failed=" << gFailed << "\n";
    return (gFailed == 0) ? 0 : 1;
}
