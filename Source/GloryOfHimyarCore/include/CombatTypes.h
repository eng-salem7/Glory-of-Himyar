#pragma once

#include <cstdint>
#include <string>
#include <vector>
#include <unordered_set>

namespace GloryOfHimyar {

enum class ECombatState : uint8_t {
    Idle,
    Windup,
    ActiveHit,
    Recovery,
    Blocking,
    Parrying,
    Dodging,
    Staggered,
    GuardBroken,
    CounterReady,
    Dead
};

enum class EAttackType : uint8_t {
    Light,
    Heavy,
    ComboFinisher,
    Counter
};

enum class EDodgeDirection : uint8_t {
    Forward,
    Backward,
    Left,
    Right
};

enum class EBodyPart : uint8_t {
    Head,
    Torso,
    LeftArm,
    RightArm,
    Legs
};

enum class EWeaponType : uint8_t {
    HimyarSword,
    Dagger,
    Spear,
    Axe,
    Bow,
    WoodenTrainingSword
};

struct FWeaponBalance {
    std::string Id;
    EWeaponType Type = EWeaponType::HimyarSword;
    float BaseDamage = 22.0f;
    float ReachMeters = 1.65f;
    float MassKg = 1.2f;
    float BalancePoint = 0.25f;
    float MaxDurability = 100.0f;
    float DurabilityLossPerHit = 1.5f;
    float DurabilityLossPerBlock = 2.5f;
    float StaminaCostLight = 14.0f;
    float StaminaCostHeavy = 28.0f;
    float WindupSeconds = 0.22f;
    float ActiveSeconds = 0.14f;
    float RecoverySeconds = 0.30f;
};

struct FCombatBalance {
    float MaxHealth = 100.0f;
    float MaxStamina = 100.0f;
    float StaminaRegenPerSec = 18.0f;
    float DodgeStaminaCost = 20.0f;
    float DodgeDurationSec = 0.32f;
    float BlockStaminaDrainMultiplier = 0.65f;
    float ParryWindowSec = 0.22f;
    float PerfectParryStaminaRefund = 15.0f;
    float CounterWindowSec = 0.75f;
    float CounterDamageMultiplier = 1.75f;
    float GuardBreakStaggerSec = 1.10f;
    float HeavyDamageMultiplier = 1.60f;
    float ComboFinisherMultiplier = 2.00f;
    int32_t MaxComboSteps = 3;
    float BleedDamagePerSec = 1.5f;
    float InjuredLimbMovePenalty = 0.20f;
    float BrokenWeaponDamageMultiplier = 0.35f;
};

struct FBodyPartInjuries {
    float Head = 0.0f;      // 0..1 severity
    float Torso = 0.0f;
    float LeftArm = 0.0f;
    float RightArm = 0.0f;
    float Legs = 0.0f;
    bool bBleeding = false;

    float GetSeverity(EBodyPart Part) const;
    void ApplyInjury(EBodyPart Part, float Amount);
    void HealAll(float Amount);
};

struct FWeaponInstance {
    std::string BalanceId;
    EWeaponType Type = EWeaponType::HimyarSword;
    float Durability = 100.0f;
    float MaxDurability = 100.0f;

    bool IsBroken() const { return Durability <= 0.0f; }
    void Repair(float Amount) {
        Durability = std::min(MaxDurability, Durability + Amount);
    }
};

struct FAttackAction {
    uint64_t SwingId = 0;
    EAttackType Type = EAttackType::Light;
    EBodyPart TargetPart = EBodyPart::Torso;
    float ElapsedSec = 0.0f;
    float WindupSec = 0.22f;
    float ActiveSec = 0.14f;
    float RecoverySec = 0.30f;
    float BaseDamage = 22.0f;
    std::unordered_set<uint64_t> HitTargets; // Prevents duplicate hits per swing
};

struct FCombatant {
    uint64_t EntityId = 0;
    std::string Name;
    bool bIsPlayer = false;

    float Health = 100.0f;
    float MaxHealth = 100.0f;
    float Stamina = 100.0f;
    float MaxStamina = 100.0f;

    ECombatState State = ECombatState::Idle;
    float StateTimerSec = 0.0f;
    float CounterWindowTimerSec = 0.0f;
    int32_t ComboStep = 0;

    EDodgeDirection LastDodgeDir = EDodgeDirection::Backward;
    FBodyPartInjuries Injuries;
    FWeaponInstance EquippedWeapon;
    FAttackAction CurrentAttack;

    bool IsAlive() const { return Health > 0.0f && State != ECombatState::Dead; }
    float GetMovementSpeedMultiplier(const FCombatBalance& Balance) const;
};

enum class EHitResultType : uint8_t {
    NoHit,
    DuplicateSwingIgnored,
    TargetDead,
    Dodged,
    PerfectParry,
    Blocked,
    GuardBroken,
    Hit
};

struct FHitResult {
    EHitResultType Type = EHitResultType::NoHit;
    float DamageApplied = 0.0f;
    float StaminaDrained = 0.0f;
    bool bCausedBleed = false;
    bool bTargetKilled = false;
};

enum class EEnemyDecision : uint8_t {
    Wait,
    LightAttack,
    HeavyAttack,
    Block,
    Dodge
};

} // namespace GloryOfHimyar
