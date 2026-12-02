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
PREMIUM_FOR_SECOND_LIFE = 3  # GameState.OpenGameOverPopup: premiumForLifeButton.interactable = premium >= 3
