#pragma once

#include "CombatTypes.h"
#include <random>

namespace GloryOfHimyar {

class FCombatSystem {
public:
    explicit FCombatSystem(const FCombatBalance& InBalance = FCombatBalance{});

    void RegisterWeapon(const FWeaponBalance& Weapon);
    const FWeaponBalance* FindWeapon(const std::string& Id) const;

    FCombatant CreateCombatant(uint64_t EntityId, const std::string& Name, bool bIsPlayer, const std::string& WeaponId);
    bool EquipWeapon(FCombatant& Combatant, const FWeaponInstance& Weapon);

    bool StartAttack(FCombatant& Attacker, EAttackType Type, EBodyPart TargetPart);
    bool StartDodge(FCombatant& Combatant, EDodgeDirection Direction);
    bool StartBlock(FCombatant& Combatant);
    bool StartParry(FCombatant& Combatant);
    void EndBlock(FCombatant& Combatant);

    FHitResult ResolveHit(FCombatant& Attacker, FCombatant& Defender, bool bInRange);
    void Tick(FCombatant& Combatant, float DeltaSec);
    void RecoverFromDeath(FCombatant& Combatant, float HealthFraction = 1.0f);

    EEnemyDecision DecideEnemyAction(const FCombatant& Enemy, const FCombatant& Player, std::mt19937& Rng) const;

    const FCombatBalance& GetBalance() const { return Balance; }

private:
    FCombatBalance Balance;
    std::vector<FWeaponBalance> WeaponTable;
    uint64_t NextSwingId = 1;

    float ComputeRawDamage(const FCombatant& Attacker, const FAttackAction& Attack) const;
};

} // namespace GloryOfHimyar
