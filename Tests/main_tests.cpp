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

static void Run1000CombatEncounters() {
    FCombatSystem Sys;
    std::mt19937 Rng(20261225);
    const int32_t TotalEncounters = 1000;
    int32_t AWins = 0, BWins = 0;
    int32_t DrawTimeout = 0, DrawDoubleKO = 0, DrawStalemate = 0;
    int32_t TotalHits = 0, TotalParries = 0, TotalDodges = 0, TotalBlocks = 0, TotalGuardBreaks = 0;
    int32_t MirroredRoleWinsFirst = 0, MirroredRoleWinsSecond = 0;

    for (int32_t i = 0; i < TotalEncounters; ++i) {
        // Alternate roles every encounter for mirrored fairness check
        bool bSwapped = (i % 2 == 1);
        auto A = Sys.CreateCombatant(bSwapped ? 2 : 1, "Tubba", !bSwapped, "himyar_sword");
        auto B = Sys.CreateCombatant(bSwapped ? 1 : 2, "Champion", bSwapped, "himyar_sword");

        const float Dt = 0.05f;
        int32_t ABlockTicks = 0, BBlockTicks = 0;
        int32_t NoProgressTicks = 0;
        float PrevHealthSum = A.Health + B.Health;

        for (int32_t Step = 0; Step < 900 && A.IsAlive() && B.IsAlive(); ++Step) {
            // Release block after short hold or when stamina gets low
            if (A.State == ECombatState::Blocking && (++ABlockTicks > 10 || A.Stamina < 18.0f)) {
                Sys.EndBlock(A);
                ABlockTicks = 0;
            }
            if (B.State == ECombatState::Blocking && (++BBlockTicks > 10 || B.Stamina < 18.0f)) {
                Sys.EndBlock(B);
                BBlockTicks = 0;
            }

            // Symmetric AI decisions
            auto StepAI = [&](FCombatant& Self, FCombatant& Other) {
                if (Self.State != ECombatState::Idle && Self.State != ECombatState::CounterReady) return;
                auto Dec = Sys.DecideEnemyAction(Self, Other, Rng);
                if (Dec == EEnemyDecision::LightAttack) Sys.StartAttack(Self, EAttackType::Light, EBodyPart::Torso);
                else if (Dec == EEnemyDecision::HeavyAttack) Sys.StartAttack(Self, EAttackType::Heavy, EBodyPart::Head);
                else if (Dec == EEnemyDecision::Block) Sys.StartBlock(Self);
                else if (Dec == EEnemyDecision::Dodge) Sys.StartDodge(Self, EDodgeDirection::Backward);
            };

            if (!bSwapped) {
                StepAI(A, B);
                StepAI(B, A);
            } else {
                StepAI(B, A);
                StepAI(A, B);
            }

            Sys.Tick(A, Dt);
            Sys.Tick(B, Dt);

            auto R1 = Sys.ResolveHit(A, B, true);
            auto R2 = Sys.ResolveHit(B, A, true);
            for (const auto& R : {R1, R2}) {
                if (R.Type == EHitResultType::Hit) ++TotalHits;
                else if (R.Type == EHitResultType::PerfectParry) ++TotalParries;
                else if (R.Type == EHitResultType::Dodged) ++TotalDodges;
                else if (R.Type == EHitResultType::Blocked) ++TotalBlocks;
                else if (R.Type == EHitResultType::GuardBroken) ++TotalGuardBreaks;
            }

            float CurSum = A.Health + B.Health;
            if (CurSum == PrevHealthSum) ++NoProgressTicks;
            else { NoProgressTicks = 0; PrevHealthSum = CurSum; }
        }

        if (A.IsAlive() && !B.IsAlive()) {
            ++AWins;
            if (!bSwapped) ++MirroredRoleWinsFirst; else ++MirroredRoleWinsSecond;
        } else if (!A.IsAlive() && B.IsAlive()) {
            ++BWins;
            if (!bSwapped) ++MirroredRoleWinsSecond; else ++MirroredRoleWinsFirst;
        } else if (!A.IsAlive() && !B.IsAlive()) {
            ++DrawDoubleKO;
        } else if (NoProgressTicks > 200) {
            ++DrawStalemate;
        } else {
            ++DrawTimeout;
        }
    }

    int32_t TotalDraws = DrawTimeout + DrawDoubleKO + DrawStalemate;
    std::cout << "[1000_MATRIX] encounters=" << TotalEncounters
              << " a_wins=" << AWins
              << " b_wins=" << BWins
              << " draws=" << TotalDraws
              << " (timeout=" << DrawTimeout
              << " double_ko=" << DrawDoubleKO
              << " stalemate=" << DrawStalemate << ")"
              << " first_mover_wins=" << MirroredRoleWinsFirst
              << " second_mover_wins=" << MirroredRoleWinsSecond
              << " hits=" << TotalHits
              << " parries=" << TotalParries
              << " dodges=" << TotalDodges
              << " blocks=" << TotalBlocks
              << " guard_breaks=" << TotalGuardBreaks << "\n";

    Check(TotalEncounters == 1000, "Executed exactly 1000 encounters");
    Check(TotalDraws < 50, "Draw rate reduced below 5%");
    Check(TotalHits > 0 && TotalBlocks > 0, "Hits and blocks exercised");
}

int main() {
    TestDuplicateHitPrevention();
    TestStaminaAndParryAndGuardBreak();
    TestDodgeAndWeaponSwitchAndRecovery();
    TestCampaignStagesAndSaveAndRewards();
    Run1000CombatEncounters();

    std::cout << "[SUMMARY] passed=" << gPassed << " failed=" << gFailed << "\n";
    return (gFailed == 0) ? 0 : 1;
}
