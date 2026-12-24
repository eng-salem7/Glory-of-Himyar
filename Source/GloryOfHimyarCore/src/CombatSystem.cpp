#include "CombatSystem.h"
#include <algorithm>
#include <cmath>

namespace GloryOfHimyar {

float FBodyPartInjuries::GetSeverity(EBodyPart Part) const {
    switch (Part) {
        case EBodyPart::Head: return Head;
        case EBodyPart::Torso: return Torso;
        case EBodyPart::LeftArm: return LeftArm;
        case EBodyPart::RightArm: return RightArm;
        case EBodyPart::Legs: return Legs;
    }
    return 0.0f;
}

void FBodyPartInjuries::ApplyInjury(EBodyPart Part, float Amount) {
    auto clampAdd = [Amount](float& Field) {
        Field = std::clamp(Field + Amount, 0.0f, 1.0f);
    };
    switch (Part) {
        case EBodyPart::Head: clampAdd(Head); break;
        case EBodyPart::Torso: clampAdd(Torso); break;
        case EBodyPart::LeftArm: clampAdd(LeftArm); break;
        case EBodyPart::RightArm: clampAdd(RightArm); break;
        case EBodyPart::Legs: clampAdd(Legs); break;
    }
    if (Amount >= 0.25f) {
        bBleeding = true;
    }
}

void FBodyPartInjuries::HealAll(float Amount) {
    auto clampSub = [Amount](float& Field) {
        Field = std::clamp(Field - Amount, 0.0f, 1.0f);
    };
    clampSub(Head);
    clampSub(Torso);
    clampSub(LeftArm);
    clampSub(RightArm);
    clampSub(Legs);
    if (Amount >= 0.2f) {
        bBleeding = false;
    }
}

float FCombatant::GetMovementSpeedMultiplier(const FCombatBalance& Balance) const {
    float penalty = Injuries.Legs * Balance.InjuredLimbMovePenalty;
    return std::max(0.45f, 1.0f - penalty);
}

FCombatSystem::FCombatSystem(const FCombatBalance& InBalance)
    : Balance(InBalance) {
    // Default data-driven weapon definitions
    RegisterWeapon({"himyar_sword", EWeaponType::HimyarSword, 22.0f, 1.65f, 1.2f, 0.25f, 100.0f, 1.5f, 2.5f, 14.0f, 28.0f, 0.22f, 0.14f, 0.30f});
    RegisterWeapon({"training_sword", EWeaponType::WoodenTrainingSword, 10.0f, 1.50f, 0.8f, 0.20f, 80.0f, 0.5f, 1.0f, 10.0f, 20.0f, 0.20f, 0.14f, 0.24f});
    RegisterWeapon({"desert_spear", EWeaponType::Spear, 24.0f, 2.40f, 1.6f, 0.40f, 90.0f, 1.8f, 3.0f, 16.0f, 30.0f, 0.26f, 0.16f, 0.34f});
    RegisterWeapon({"dagger", EWeaponType::Dagger, 15.0f, 1.00f, 0.45f, 0.10f, 75.0f, 1.2f, 3.5f, 9.0f, 18.0f, 0.14f, 0.10f, 0.20f});
}

void FCombatSystem::RegisterWeapon(const FWeaponBalance& Weapon) {
    for (auto& Existing : WeaponTable) {
        if (Existing.Id == Weapon.Id) {
            Existing = Weapon;
            return;
        }
    }
    WeaponTable.push_back(Weapon);
}

const FWeaponBalance* FCombatSystem::FindWeapon(const std::string& Id) const {
    for (const auto& W : WeaponTable) {
        if (W.Id == Id) return &W;
    }
    return nullptr;
}

FCombatant FCombatSystem::CreateCombatant(uint64_t EntityId, const std::string& Name, bool bIsPlayer, const std::string& WeaponId) {
    FCombatant C;
    C.EntityId = EntityId;
    C.Name = Name;
    C.bIsPlayer = bIsPlayer;
    C.Health = Balance.MaxHealth;
    C.MaxHealth = Balance.MaxHealth;
    C.Stamina = Balance.MaxStamina;
    C.MaxStamina = Balance.MaxStamina;
    C.State = ECombatState::Idle;

    if (const FWeaponBalance* W = FindWeapon(WeaponId)) {
        C.EquippedWeapon = {W->Id, W->Type, W->MaxDurability, W->MaxDurability};
    } else if (!WeaponTable.empty()) {
        const auto& W = WeaponTable.front();
        C.EquippedWeapon = {W.Id, W.Type, W.MaxDurability, W.MaxDurability};
    }
    return C;
}

bool FCombatSystem::EquipWeapon(FCombatant& Combatant, const FWeaponInstance& Weapon) {
    if (!Combatant.IsAlive()) return false;
    if (Combatant.State == ECombatState::ActiveHit || Combatant.State == ECombatState::Staggered) {
        return false;
    }
    Combatant.EquippedWeapon = Weapon;
    Combatant.ComboStep = 0;
    return true;
}

bool FCombatSystem::StartAttack(FCombatant& Attacker, EAttackType Type, EBodyPart TargetPart) {
    if (!Attacker.IsAlive()) return false;
    if (Attacker.State != ECombatState::Idle &&
        Attacker.State != ECombatState::Blocking &&
        Attacker.State != ECombatState::CounterReady) {
        return false;
    }

    const FWeaponBalance* W = FindWeapon(Attacker.EquippedWeapon.BalanceId);
    if (!W) return false;

    EAttackType EffectiveType = Type;
    if (Attacker.State == ECombatState::CounterReady) {
        EffectiveType = EAttackType::Counter;
        Attacker.CounterWindowTimerSec = 0.0f;
    } else if (Type == EAttackType::Light && Attacker.ComboStep >= Balance.MaxComboSteps - 1) {
        EffectiveType = EAttackType::ComboFinisher;
    }

    float Cost = (EffectiveType == EAttackType::Heavy) ? W->StaminaCostHeavy : W->StaminaCostLight;
    if (EffectiveType == EAttackType::Counter) {
        Cost *= 0.5f;
    }
    if (Attacker.Stamina < Cost) return false;

    Attacker.Stamina = std::max(0.0f, Attacker.Stamina - Cost);
    Attacker.State = ECombatState::Windup;
    Attacker.StateTimerSec = W->WindupSeconds;

    FAttackAction Action;
    Action.SwingId = NextSwingId++;
    Action.Type = EffectiveType;
    Action.TargetPart = TargetPart;
    Action.ElapsedSec = 0.0f;
    Action.WindupSec = W->WindupSeconds;
    Action.ActiveSec = W->ActiveSeconds;
    Action.RecoverySec = W->RecoverySeconds;
    Action.BaseDamage = W->BaseDamage;
    Attacker.CurrentAttack = std::move(Action);

    if (EffectiveType == EAttackType::Light) {
        Attacker.ComboStep = (Attacker.ComboStep + 1) % Balance.MaxComboSteps;
    } else {
        Attacker.ComboStep = 0;
    }
    return true;
}

bool FCombatSystem::StartDodge(FCombatant& Combatant, EDodgeDirection Direction) {
    if (!Combatant.IsAlive()) return false;
    if (Combatant.State != ECombatState::Idle &&
        Combatant.State != ECombatState::Blocking &&
        Combatant.State != ECombatState::CounterReady) {
        return false; // No free cancel out of recovery/stagger/guard-break
    }
    if (Combatant.Stamina < Balance.DodgeStaminaCost) return false;

    Combatant.Stamina = std::max(0.0f, Combatant.Stamina - Balance.DodgeStaminaCost);
    Combatant.State = ECombatState::Dodging;
    Combatant.StateTimerSec = Balance.DodgeDurationSec;
    Combatant.LastDodgeDir = Direction;
    Combatant.ComboStep = 0;
    return true;
}

bool FCombatSystem::StartBlock(FCombatant& Combatant) {
    if (!Combatant.IsAlive()) return false;
    if (Combatant.State != ECombatState::Idle && Combatant.State != ECombatState::Blocking) return false;
    Combatant.State = ECombatState::Blocking;
    Combatant.StateTimerSec = 0.0f;
    return true;
}

bool FCombatSystem::StartParry(FCombatant& Combatant) {
    if (!Combatant.IsAlive()) return false;
    if (Combatant.State != ECombatState::Idle && Combatant.State != ECombatState::Blocking) return false;
    Combatant.State = ECombatState::Parrying;
    Combatant.StateTimerSec = Balance.ParryWindowSec;
    return true;
}

void FCombatSystem::EndBlock(FCombatant& Combatant) {
    if (Combatant.State == ECombatState::Blocking) {
        Combatant.State = ECombatState::Idle;
    }
}

float FCombatSystem::ComputeRawDamage(const FCombatant& Attacker, const FAttackAction& Attack) const {
    float Dmg = Attack.BaseDamage;
    switch (Attack.Type) {
        case EAttackType::Light: break;
        case EAttackType::Heavy: Dmg *= Balance.HeavyDamageMultiplier; break;
        case EAttackType::ComboFinisher: Dmg *= Balance.ComboFinisherMultiplier; break;
        case EAttackType::Counter: Dmg *= Balance.CounterDamageMultiplier; break;
    }
    if (Attacker.EquippedWeapon.IsBroken()) {
        Dmg *= Balance.BrokenWeaponDamageMultiplier;
    }
    float ArmPenalty = Attacker.Injuries.RightArm * 0.25f;
    Dmg *= std::max(0.55f, 1.0f - ArmPenalty);
    return Dmg;
}

FHitResult FCombatSystem::ResolveHit(FCombatant& Attacker, FCombatant& Defender, bool bInRange) {
    FHitResult Result;
    if (!Attacker.IsAlive() || !bInRange) return Result;
    if (Attacker.State != ECombatState::ActiveHit) return Result;
    if (!Defender.IsAlive()) {
        Result.Type = EHitResultType::TargetDead;
        return Result;
    }

    // Prevent duplicate damage from the same swing
    if (Attacker.CurrentAttack.HitTargets.count(Defender.EntityId) > 0) {
        Result.Type = EHitResultType::DuplicateSwingIgnored;
        return Result;
    }
    Attacker.CurrentAttack.HitTargets.insert(Defender.EntityId);

    const FWeaponBalance* AttWeapon = FindWeapon(Attacker.EquippedWeapon.BalanceId);
    const FWeaponBalance* DefWeapon = FindWeapon(Defender.EquippedWeapon.BalanceId);
    float RawDamage = ComputeRawDamage(Attacker, Attacker.CurrentAttack);

    // Dodge immunity
    if (Defender.State == ECombatState::Dodging) {
        Result.Type = EHitResultType::Dodged;
        return Result;
    }

    // Perfect Parry
    if (Defender.State == ECombatState::Parrying) {
        Result.Type = EHitResultType::PerfectParry;
        Defender.Stamina = std::min(Defender.MaxStamina, Defender.Stamina + Balance.PerfectParryStaminaRefund);
        Defender.State = ECombatState::CounterReady;
        Defender.CounterWindowTimerSec = Balance.CounterWindowSec;

        Attacker.State = ECombatState::Staggered;
        Attacker.StateTimerSec = Balance.GuardBreakStaggerSec * 0.7f;
        return Result;
    }

    // Block / Guard Break
    if (Defender.State == ECombatState::Blocking) {
        float StaminaDrain = RawDamage * Balance.BlockStaminaDrainMultiplier;
        Defender.Stamina -= StaminaDrain;
        Result.StaminaDrained = StaminaDrain;
        if (DefWeapon) {
            Defender.EquippedWeapon.Durability = std::max(0.0f, Defender.EquippedWeapon.Durability - DefWeapon->DurabilityLossPerBlock);
        }
        if (Defender.Stamina <= 0.0f) {
            Defender.Stamina = 0.0f;
            Defender.State = ECombatState::GuardBroken;
            Defender.StateTimerSec = Balance.GuardBreakStaggerSec;
            Result.Type = EHitResultType::GuardBroken;
            return Result;
        }
        Result.Type = EHitResultType::Blocked;
        return Result;
    }

    // Full Hit
    Defender.Health = std::max(0.0f, Defender.Health - RawDamage);
    Result.Type = EHitResultType::Hit;
    Result.DamageApplied = RawDamage;

    float InjuryAmount = std::clamp(RawDamage / 120.0f, 0.05f, 0.40f);
    Defender.Injuries.ApplyInjury(Attacker.CurrentAttack.TargetPart, InjuryAmount);
    Result.bCausedBleed = Defender.Injuries.bBleeding;

    if (AttWeapon) {
        Attacker.EquippedWeapon.Durability = std::max(0.0f, Attacker.EquippedWeapon.Durability - AttWeapon->DurabilityLossPerHit);
    }

    if (Defender.Health <= 0.0f) {
        Defender.State = ECombatState::Dead;
        Defender.StateTimerSec = 0.0f;
        Result.bTargetKilled = true;
    } else {
        Defender.State = ECombatState::Staggered;
        Defender.StateTimerSec = 0.20f;
    }
    return Result;
}

void FCombatSystem::Tick(FCombatant& Combatant, float DeltaSec) {
    if (DeltaSec <= 0.0f || !Combatant.IsAlive()) return;

    // Bleed over time
    if (Combatant.Injuries.bBleeding) {
        Combatant.Health = std::max(0.0f, Combatant.Health - Balance.BleedDamagePerSec * DeltaSec);
        if (Combatant.Health <= 0.0f) {
            Combatant.State = ECombatState::Dead;
            Combatant.StateTimerSec = 0.0f;
            return;
        }
    }

    // Counter window countdown
    if (Combatant.CounterWindowTimerSec > 0.0f) {
        Combatant.CounterWindowTimerSec = std::max(0.0f, Combatant.CounterWindowTimerSec - DeltaSec);
        if (Combatant.CounterWindowTimerSec == 0.0f && Combatant.State == ECombatState::CounterReady) {
            Combatant.State = ECombatState::Idle;
        }
    }

    // Stamina regen when not attacking/dodging/blocking
    if (Combatant.State == ECombatState::Idle || Combatant.State == ECombatState::CounterReady) {
        Combatant.Stamina = std::min(Combatant.MaxStamina, Combatant.Stamina + Balance.StaminaRegenPerSec * DeltaSec);
    }

    // State timer transitions
    if (Combatant.State == ECombatState::Windup) {
        Combatant.StateTimerSec -= DeltaSec;
        if (Combatant.StateTimerSec <= 0.0f) {
            Combatant.State = ECombatState::ActiveHit;
            Combatant.StateTimerSec = Combatant.CurrentAttack.ActiveSec;
        }
    } else if (Combatant.State == ECombatState::ActiveHit) {
        Combatant.StateTimerSec -= DeltaSec;
        if (Combatant.StateTimerSec <= 0.0f) {
            Combatant.State = ECombatState::Recovery;
            Combatant.StateTimerSec = Combatant.CurrentAttack.RecoverySec;
        }
    } else if (Combatant.State == ECombatState::Recovery ||
               Combatant.State == ECombatState::Dodging ||
               Combatant.State == ECombatState::Parrying ||
               Combatant.State == ECombatState::Staggered ||
               Combatant.State == ECombatState::GuardBroken) {
        Combatant.StateTimerSec -= DeltaSec;
        if (Combatant.StateTimerSec <= 0.0f) {
            if (Combatant.State == ECombatState::GuardBroken) {
                Combatant.Stamina = std::max(Combatant.Stamina, 15.0f);
            }
            Combatant.State = ECombatState::Idle;
            Combatant.StateTimerSec = 0.0f;
        }
    }
}

void FCombatSystem::RecoverFromDeath(FCombatant& Combatant, float HealthFraction) {
    Combatant.Health = std::clamp(HealthFraction, 0.1f, 1.0f) * Combatant.MaxHealth;
    Combatant.Stamina = Combatant.MaxStamina;
    Combatant.State = ECombatState::Idle;
    Combatant.StateTimerSec = 0.0f;
    Combatant.CounterWindowTimerSec = 0.0f;
    Combatant.ComboStep = 0;
    Combatant.Injuries.HealAll(1.0f);
}

EEnemyDecision FCombatSystem::DecideEnemyAction(const FCombatant& Enemy, const FCombatant& Player, std::mt19937& Rng) const {
    if (!Enemy.IsAlive() || !Player.IsAlive()) return EEnemyDecision::Wait;
    if (Enemy.State != ECombatState::Idle && Enemy.State != ECombatState::Blocking) return EEnemyDecision::Wait;

    // Does NOT read future player inputs; reacts only to current observable state.
    std::uniform_int_distribution<int> Roll(0, 99);
    int V = Roll(Rng);

    if (Player.State == ECombatState::Windup) {
        if (V < 45) return EEnemyDecision::Block;
        if (V < 70) return EEnemyDecision::Dodge;
        return EEnemyDecision::Wait;
    }

    if (Enemy.Stamina < 20.0f) {
        return EEnemyDecision::Wait;
    }

    if (V < 50) return EEnemyDecision::LightAttack;
    if (V < 75) return EEnemyDecision::HeavyAttack;
    if (V < 90) return EEnemyDecision::Block;
    return EEnemyDecision::Wait;
}

} // namespace GloryOfHimyar
