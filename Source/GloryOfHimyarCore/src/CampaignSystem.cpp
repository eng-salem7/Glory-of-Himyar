#include "CampaignSystem.h"
#include <sstream>

namespace GloryOfHimyar {

FCampaignSystem::FCampaignSystem() {
    InitDefaultObjectives();
    InitDefaultDialogues();
    SaveCheckpoint("stage01_start");
}

void FCampaignSystem::InitDefaultObjectives() {
    StageObjectives[EStageId::Stage01_PalaceCourtyard] = {
        {"s1_dawn_training", "إتمام تدريب الفجر والصد المضاد", "Complete dawn training and counter parry", false},
        {"s1_alarm_battle", "حماية بوابة القصر بعد الإنذار", "Defend the palace gate after the alarm", false},
        {"s1_evacuation_choice", "فتح باب الإخلاء لإنقاذ الحداد (اختياري)", "Open evacuation gate to rescue the blacksmith (optional)", false},
        {"s1_royal_seal", "حمل الختم الملكي والخروج من باب السقيا", "Carry the Royal Seal and exit via the water gate", false}
    };
    StageObjectives[EStageId::Stage02_DesertEscape] = {
        {"s2_read_tracks", "قراءة الآثار وإدارة الماء", "Read tracks and manage water", false},
        {"s2_caravan_or_messenger", "حماية القافلة أو تعقب أثر الرسول", "Protect the caravan or track the messenger", false},
        {"s2_survive_storm", "عبور العاصفة الرملية", "Survive the sandstorm", false},
        {"s2_reach_oasis", "الوصول إلى الواحة مع الدليل", "Reach the oasis with the guide", false}
    };
    StageObjectives[EStageId::Stage03_BadiaAlliance] = {
        {"s3_retrieve_supplies", "استعادة المؤن من حصن المخيم", "Recover supplies from the nearby fort", false},
        {"s3_blacksmith_check", "الوصول إلى الحداد أو أدوات الإصلاح الأساسية", "Meet the rescued blacksmith or use basic repair tools", false},
        {"s3_council_oath", "تسجيل أول تحالف في مجلس القبيلة", "Swear the first alliance at the tribal council", false}
    };
}

void FCampaignSystem::InitDefaultDialogues() {
    RegisterDialogue({"intro_horn", "صوت الأبواق تغيّر يا سيدي الأمير! احمِ البوابة فورًا!", "The horns have changed, my Prince! Defend the gate immediately!"});
    RegisterDialogue({"blacksmith_saved", "سأحفظ لك هذا الجميل، وسأصلح سيفك في معسكر البادية.", "I will repay this debt and forge your blade at the Badia camp."});
    RegisterDialogue({"oasis_reached", "وصلنا إلى الماء حيّين يا تُبّع... الآن نبحث عن الحلفاء.", "We reached the water alive, Tubba... now we seek allies."});
    RegisterDialogue({"council_oath", "عهد البادية قد سُجّل. لن تقف حِمير وحدها بعد اليوم.", "The Badia covenant is sealed. Himyar will no longer stand alone."});
}

bool FCampaignSystem::IsStageUnlocked(EStageId Stage) const {
    return static_cast<int32_t>(Stage) <= State.HighestUnlockedStage;
}

bool FCampaignSystem::EnterStage(EStageId Stage) {
    if (!IsStageUnlocked(Stage)) return false;
    State.CurrentStage = Stage;
    return true;
}

bool FCampaignSystem::CompleteObjective(const std::string& ObjectiveId) {
    if (State.CompletedObjectives.count(ObjectiveId) > 0) return false;
    State.CompletedObjectives.insert(ObjectiveId);
    for (auto& [Stage, List] : StageObjectives) {
        for (auto& Obj : List) {
            if (Obj.ObjectiveId == ObjectiveId) {
                Obj.bCompleted = true;
                return true;
            }
        }
    }
    return true;
}

bool FCampaignSystem::IsObjectiveCompleted(const std::string& ObjectiveId) const {
    return State.CompletedObjectives.count(ObjectiveId) > 0;
}

bool FCampaignSystem::GrantReward(const std::string& RewardId, int64_t Gold, int64_t Silver, int64_t Copper, const FInventoryItem* OptionalItem) {
    if (State.ClaimedRewardIds.count(RewardId) > 0) {
        return false; // Duplicate reward strictly blocked
    }
    State.ClaimedRewardIds.insert(RewardId);
    State.Gold += Gold;
    State.Silver += Silver;
    State.Copper += Copper;
    if (OptionalItem) {
        AddItem(*OptionalItem);
    }
    return true;
}

bool FCampaignSystem::AddItem(const FInventoryItem& Item) {
    if (Item.ItemId.empty() || Item.Quantity <= 0) return false;
    auto& Slot = State.Inventory[Item.ItemId];
    if (Slot.ItemId.empty()) {
        Slot = Item;
    } else {
        Slot.Quantity += Item.Quantity;
    }
    return true;
}

int32_t FCampaignSystem::GetItemQuantity(const std::string& ItemId) const {
    auto It = State.Inventory.find(ItemId);
    return (It != State.Inventory.end()) ? It->second.Quantity : 0;
}

void FCampaignSystem::SetBlacksmithRescued(bool bRescued) {
    State.bBlacksmithRescued = bRescued;
    if (bRescued) {
        CompleteObjective("s1_evacuation_choice");
    }
}

void FCampaignSystem::SetCaravanDecision(bool bProtectedCaravan) {
    State.bCaravanProtected = bProtectedCaravan;
    State.bMessengerTrailFollowed = !bProtectedCaravan;
    CompleteObjective("s2_caravan_or_messenger");
}

void FCampaignSystem::SetHorseLost(bool bLost) {
    State.bHorseLost = bLost;
}

void FCampaignSystem::SetFortResolution(bool bStealth) {
    State.bFortStealthCompleted = bStealth;
    State.bFortCommanderDefeated = !bStealth;
    CompleteObjective("s3_retrieve_supplies");
}

void FCampaignSystem::RecordRoyalSealTaken() {
    State.bRoyalSealCarried = true;
    CompleteObjective("s1_royal_seal");
}

bool FCampaignSystem::CompleteStage(EStageId Stage) {
    if (Stage == EStageId::Stage01_PalaceCourtyard && !State.bRoyalSealCarried) {
        return false; // Cannot complete Stage 1 without the Royal Seal
    }
    if (Stage == EStageId::Stage03_BadiaAlliance) {
        State.bTribeAllianceSworn = true;
        CompleteObjective("s3_council_oath");
    }
    int32_t NextStage = static_cast<int32_t>(Stage) + 1;
    if (NextStage > State.HighestUnlockedStage) {
        State.HighestUnlockedStage = NextStage;
    }
    return true;
}

void FCampaignSystem::SaveCheckpoint(const std::string& CheckpointId) {
    State.CheckpointId = CheckpointId;
    Checkpoints[CheckpointId] = State;
}

bool FCampaignSystem::RestoreCheckpoint(const std::string& CheckpointId) {
    auto It = Checkpoints.find(CheckpointId);
    if (It == Checkpoints.end()) return false;

    // Preserve claimed rewards to guarantee no reward duplication on reload
    auto ClaimedBackup = State.ClaimedRewardIds;
    State = It->second;
    State.ClaimedRewardIds.insert(ClaimedBackup.begin(), ClaimedBackup.end());
    return true;
}

std::string FCampaignSystem::SerializeSave() const {
    std::ostringstream Out;
    Out << "VER=" << State.SchemaVersion << "\n"
        << "STAGE=" << static_cast<int32_t>(State.CurrentStage) << "\n"
        << "UNLOCKED=" << State.HighestUnlockedStage << "\n"
        << "BLACKSMITH=" << (State.bBlacksmithRescued ? 1 : 0) << "\n"
        << "CARAVAN=" << (State.bCaravanProtected ? 1 : 0) << "\n"
        << "HORSE_LOST=" << (State.bHorseLost ? 1 : 0) << "\n"
        << "SEAL=" << (State.bRoyalSealCarried ? 1 : 0) << "\n"
        << "GOLD=" << State.Gold << "\n"
        << "SILVER=" << State.Silver << "\n"
        << "COPPER=" << State.Copper << "\n"
        << "REWARDS=";
    bool First = true;
    for (const auto& R : State.ClaimedRewardIds) {
        if (!First) Out << ",";
        Out << R;
        First = false;
    }
    Out << "\n";
    return Out.str();
}

bool FCampaignSystem::DeserializeSave(const std::string& Data) {
    if (Data.empty()) return false;
    FSaveSnapshot Parsed;
    std::istringstream In(Data);
    std::string Line;
    bool SawVersion = false;
    while (std::getline(In, Line)) {
        auto Pos = Line.find('=');
        if (Pos == std::string::npos) continue;
        std::string Key = Line.substr(0, Pos);
        std::string Val = Line.substr(Pos + 1);
        if (Key == "VER") {
            Parsed.SchemaVersion = static_cast<uint32_t>(std::stoul(Val));
            SawVersion = true;
        } else if (Key == "STAGE") {
            Parsed.CurrentStage = static_cast<EStageId>(std::stoi(Val));
        } else if (Key == "UNLOCKED") {
            Parsed.HighestUnlockedStage = std::stoi(Val);
        } else if (Key == "BLACKSMITH") {
            Parsed.bBlacksmithRescued = (Val == "1");
        } else if (Key == "CARAVAN") {
            Parsed.bCaravanProtected = (Val == "1");
            Parsed.bMessengerTrailFollowed = !Parsed.bCaravanProtected;
        } else if (Key == "HORSE_LOST") {
            Parsed.bHorseLost = (Val == "1");
        } else if (Key == "SEAL") {
            Parsed.bRoyalSealCarried = (Val == "1");
        } else if (Key == "GOLD") {
            Parsed.Gold = std::stoll(Val);
        } else if (Key == "SILVER") {
            Parsed.Silver = std::stoll(Val);
        } else if (Key == "COPPER") {
            Parsed.Copper = std::stoll(Val);
        } else if (Key == "REWARDS" && !Val.empty()) {
            std::istringstream RS(Val);
            std::string Token;
            while (std::getline(RS, Token, ',')) {
                if (!Token.empty()) Parsed.ClaimedRewardIds.insert(Token);
            }
        }
    }
    if (!SawVersion) return false;
    State = std::move(Parsed);
    return true;
}

void FCampaignSystem::RegisterDialogue(const FLocalizedText& Entry) {
    Dialogues[Entry.Key] = Entry;
}

const std::string& FCampaignSystem::GetDialogue(const std::string& Key, ELanguage Lang) const {
    auto It = Dialogues.find(Key);
    if (It == Dialogues.end()) return EmptyText;
    return It->second.Get(Lang);
}

const std::vector<FStageObjective>& FCampaignSystem::GetStageObjectives(EStageId Stage) const {
    return StageObjectives.at(Stage);
}

} // namespace GloryOfHimyar
