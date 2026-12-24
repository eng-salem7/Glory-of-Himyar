#pragma once

#include <cstdint>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

namespace GloryOfHimyar {

enum class EStageId : uint8_t {
    Stage01_PalaceCourtyard = 1,
    Stage02_DesertEscape = 2,
    Stage03_BadiaAlliance = 3
};

enum class ELanguage : uint8_t {
    Arabic,
    English
};

struct FLocalizedText {
    std::string Key;
    std::string Arabic;
    std::string English;

    const std::string& Get(ELanguage Lang) const {
        return (Lang == ELanguage::Arabic) ? Arabic : English;
    }
};

struct FInventoryItem {
    std::string ItemId;
    std::string DisplayNameAr;
    std::string DisplayNameEn;
    int32_t Quantity = 0;
    float WeightKg = 0.0f;
};

struct FStageObjective {
    std::string ObjectiveId;
    std::string DescriptionAr;
    std::string DescriptionEn;
    bool bCompleted = false;
};

struct FSaveSnapshot {
    uint32_t SchemaVersion = 1;
    EStageId CurrentStage = EStageId::Stage01_PalaceCourtyard;
    std::string CheckpointId;
    int32_t HighestUnlockedStage = 1;

    // Key branching decisions from START.md
    bool bBlacksmithRescued = false;
    bool bCaravanProtected = false;
    bool bMessengerTrailFollowed = false;
    bool bHorseLost = false;
    bool bFortStealthCompleted = false;
    bool bFortCommanderDefeated = false;
    bool bTribeAllianceSworn = false;
    bool bRoyalSealCarried = false;

    // Integer currency units (no floating point drift)
    int64_t Gold = 0;
    int64_t Silver = 0;
    int64_t Copper = 0;

    std::unordered_set<std::string> ClaimedRewardIds;
    std::unordered_set<std::string> CompletedObjectives;
    std::unordered_map<std::string, FInventoryItem> Inventory;
};

class FCampaignSystem {
public:
    FCampaignSystem();

    bool IsStageUnlocked(EStageId Stage) const;
    bool EnterStage(EStageId Stage);

    bool CompleteObjective(const std::string& ObjectiveId);
    bool IsObjectiveCompleted(const std::string& ObjectiveId) const;

    // Reward deduplication: returns false if RewardId was already claimed
    bool GrantReward(const std::string& RewardId, int64_t Gold, int64_t Silver, int64_t Copper, const FInventoryItem* OptionalItem = nullptr);
    bool AddItem(const FInventoryItem& Item);
    int32_t GetItemQuantity(const std::string& ItemId) const;

    // Branching decisions
    void SetBlacksmithRescued(bool bRescued);
    void SetCaravanDecision(bool bProtectedCaravan);
    void SetHorseLost(bool bLost);
    void SetFortResolution(bool bStealth);
    void RecordRoyalSealTaken();
    bool CompleteStage(EStageId Stage);

    // Checkpoints & safe atomic-style save/restore
    void SaveCheckpoint(const std::string& CheckpointId);
    bool RestoreCheckpoint(const std::string& CheckpointId);
    std::string SerializeSave() const;
    bool DeserializeSave(const std::string& Data);

    // Dialogue lookup
    void RegisterDialogue(const FLocalizedText& Entry);
    const std::string& GetDialogue(const std::string& Key, ELanguage Lang) const;

    const FSaveSnapshot& GetState() const { return State; }
    const std::vector<FStageObjective>& GetStageObjectives(EStageId Stage) const;

private:
    FSaveSnapshot State;
    std::unordered_map<std::string, FSaveSnapshot> Checkpoints;
    std::unordered_map<EStageId, std::vector<FStageObjective>> StageObjectives;
    std::unordered_map<std::string, FLocalizedText> Dialogues;
    std::string EmptyText;

    void InitDefaultObjectives();
    void InitDefaultDialogues();
};

} // namespace GloryOfHimyar
