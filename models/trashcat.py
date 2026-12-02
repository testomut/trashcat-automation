"""Names taken from the TrashCat sources (alttester/trashcat@master). Every name here was checked against
Assets/Scenes/*.unity or Assets/Scripts/**; see docs/Phase1-Analysis.md for where each one lives."""

from __future__ import annotations

from models.game import Component


class Scenes:
    START = "Start"
    MAIN = "Main"
    SHOP = "Shop"


class Components:
    TRACK_MANAGER = Component("TrackManager")
    CHARACTER_INPUT = Component("CharacterInputController")
    CHARACTER_COLLIDER = Component("CharacterCollider")
    GAME_STATE = Component("GameState")
    LOADOUT_STATE = Component("LoadoutState")


class StaticTypes:
    PLAYER_DATA = Component("PlayerData")
    TIME = Component("UnityEngine.Time", "UnityEngine.CoreModule")
    APPLICATION = Component("UnityEngine.Application", "UnityEngine.CoreModule")
    AUDIO_LISTENER = Component("UnityEngine.AudioListener", "UnityEngine.AudioModule")


RUN_BUTTON_READY_TEXT = "Run!"  # LoadoutState.Tick sets it once ThemeDatabase and CharacterDatabase are loaded

# CharacterInputController: lanes 0..2, k_StartingLane = 1; ChangeLane ignores a move outside 0..2.
LANE_LEFT, LANE_MIDDLE, LANE_RIGHT = 0, 1, 2
START_LANE = LANE_MIDDLE
MAX_LIVES = 3  # CharacterInputController.maxLife default and GameState.k_MaxLives
ACCELERATION_PER_S = 0.2  # TrackManager.k_Acceleration: speed gain per second of game time, up to maxSpeed
POST_HIT_INVINCIBLE_S = 2.0  # CharacterCollider.k_DefaultInvinsibleTime after a non-fatal hit


SCORE2_DURATION_S = 10.0  # Prefabs/Powerup/ScoreMultiplier.prefab: duration (game time)
SCORE2_SHOP_NAME = "x2"  # Score2Multiplier.GetConsumableName
SCORE2_PRICE = 750  # Score2Multiplier.GetPrice
SCORE2_TYPE = 2  # Consumable.ConsumableType.SCORE_MULTIPLAYER (NONE=0, COIN_MAG=1, SCORE_MULTIPLAYER=2, ...)


class Obstacles:
    """Obstacle prefab names (Assets/Bundles/Themes/*/Obstacles). Instances are named '<prefab>(Clone)'."""

    NAME_PART = "Obstacle"
    LOW_BARRIER = "ObstacleLowBarrier"  # AllLaneObstacle: blocks every lane, cleared by jumping
    HIGH_BARRIER = "ObstacleHighBarrier"  # AllLaneObstacle: blocks every lane, cleared by sliding
    ALL_LANE = (LOW_BARRIER, HIGH_BARRIER)


PREMIUM_FOR_SECOND_LIFE = 3  # GameState.OpenGameOverPopup: premiumForLifeButton.interactable = premium >= 3
