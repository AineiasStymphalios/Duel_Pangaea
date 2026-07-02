#
#	FILE:	 Pangaea.py
#	AUTHOR:  Bob Thomas (Sirian)
#	CONTRIB: Soren Johnson, Andy Szybalski
#	PURPOSE: Global map script - Simulates a Pan-Earth SuperContinent
#-----------------------------------------------------------------------------
#	Copyright (c) 2005 Firaxis Games, Inc. All rights reserved.
#-----------------------------------------------------------------------------
#

from CvPythonExtensions import *
import CvUtil
import CvMapGeneratorUtil
from CvMapGeneratorUtil import MultilayeredFractal
from CvMapGeneratorUtil import HintedWorld
from CvMapGeneratorUtil import TerrainGenerator
from CvMapGeneratorUtil import FeatureGenerator

bTeamPlacement = False
teamRegionMap = {}
teamAreaMap = {}
bDebugSignsEnabled = False
bTeamStartsEnabled = False
teamStartRegionMap = {}
_TEAM_START_PLOT_MAP = None
START_MAX_ADJACENT_WATER_TILES = 2

def getDescription():
	return "TXT_KEY_MAP_SCRIPT_PANGAEA_DESCR"

def getNumCustomMapOptions():
	return 8
	
def getCustomMapOptionName(argsList):
	[iOption] = argsList
	if iOption == 0:
		return unicode(CyTranslator().getText("TXT_KEY_MAP_SCRIPT_SHORELINE", ()))
	elif iOption == 1:
		return "World Wrap"
	elif iOption == 2:
		return "Land Food Across Map"
	elif iOption == 3:
		return "Land Food on Starts"
	elif iOption == 4:
		return "Strategics on starts"
	elif iOption == 5:
		return "Custom Resource Balancing"
	elif iOption == 6:
		return "Debug Signs"
	elif iOption == 7:
		return "Team Starts"
	return ""
	
def getNumCustomMapOptionValues(argsList):
	[iOption] = argsList
	if iOption == 0: return 4
	elif iOption == 1: return 3
	elif iOption == 2: return 4
	elif iOption == 3: return 4
	elif iOption == 4: return 3
	elif iOption == 5: return 2
	elif iOption == 6: return 2
	elif iOption == 7: return 2
	return 0
	
def getCustomMapOptionDescAt(argsList):
	[iOption, iSelection] = argsList
	if iOption == 0:
		selection_names = ["TXT_KEY_MAP_SCRIPT_RANDOM",
		                   "TXT_KEY_MAP_SCRIPT_NATURAL",
		                   "TXT_KEY_MAP_SCRIPT_PRESSED",
		                   "TXT_KEY_MAP_SCRIPT_SOLID"]
		return unicode(CyTranslator().getText(selection_names[iSelection], ()))
	elif iOption == 1:
		if iSelection == 0: return "Flat"
		elif iSelection == 1: return "Cylindrical"
		return "Toroidal"
	elif iOption == 2:
		if iSelection == 0: return "Disabled"
		elif iSelection == 1: return "1 per 4x4 tiles"
		elif iSelection == 2: return "1 per 5x5 tiles"
		return "1 per 6x6 tiles"
	elif iOption == 3:
		if iSelection == 0: return "Disabled"
		elif iSelection == 1: return "At least 1"
		elif iSelection == 2: return "At least 2"
		return "At least 3"
	elif iOption == 4:
		if iSelection == 0: return "Disabled"
		elif iSelection == 1: return "Ensure Copper"
		return "Ensure Copper, Iron, Horse"
	elif iOption == 5:
		if iSelection == 0: return "Disabled"
		return "Wipe Ivory, Ensure Stone + Marble"
	elif iOption == 6:
		if iSelection == 0: return "Disabled"
		return "Enabled"
	elif iOption == 7:
		if iSelection == 0: return "Disabled"
		return "Enabled"
	return ""
	
def getCustomMapOptionDefault(argsList):
	[iOption] = argsList
	if iOption == 1: return 1
	elif iOption == 3: return 1
	elif iOption == 4: return 1
	elif iOption == 5: return 1
	elif iOption == 7: return 1
	return 0

def isRandomCustomMapOption(argsList):
	# Disable default Random and implement custom "weighted" Random.
	return false

def getWrapX():
	map = CyMap()
	return (map.getCustomMapOption(1) == 1 or map.getCustomMapOption(1) == 2)

def getWrapY():
	map = CyMap()
	return (map.getCustomMapOption(1) == 2)

def isAdvancedMap():
	"This map should show up in simple mode"
	return 0

def getGridSize(argsList):
	# Reduce grid sizes by one level.
	grid_sizes = {
		WorldSizeTypes.WORLDSIZE_DUEL:		(8,5),
		WorldSizeTypes.WORLDSIZE_TINY:		(10,6),
		WorldSizeTypes.WORLDSIZE_SMALL:		(13,8),
		WorldSizeTypes.WORLDSIZE_STANDARD:	(16,10),
		WorldSizeTypes.WORLDSIZE_LARGE:		(21,13),
		WorldSizeTypes.WORLDSIZE_HUGE:		(26,16)
	}

	if (argsList[0] == -1): # (-1,) is passed to function on loads
		return []
	[eWorldSize] = argsList
	return grid_sizes[eWorldSize]

def beforeGeneration():
	# Detect whether this game is primarily a team game or not. (1v1 treated as a team game!)
	# Team games, everybody starts on the coast. Otherwise, start anywhere on the pangaea.
	global isTeamGame
	global bDebugSignsEnabled
	global bTeamStartsEnabled
	global teamStartRegionMap
	global _TEAM_START_PLOT_MAP
	gc = CyGlobalContext()
	map = CyMap()
	bDebugSignsEnabled = (map.getCustomMapOption(6) == 1)
	bTeamStartsEnabled = False
	teamStartRegionMap.clear()
	_TEAM_START_PLOT_MAP = None
	iPlayers = gc.getGame().countCivPlayersEverAlive()
	iTeams = gc.getGame().countCivTeamsEverAlive()
	if iPlayers >= iTeams * 2 or iPlayers == 2:
		isTeamGame = True
	else:
		isTeamGame = False

	activeTeams = []
	for iPlayer in range(gc.getMAX_CIV_PLAYERS()):
		pPlayer = gc.getPlayer(iPlayer)
		if pPlayer.isEverAlive():
			iTeam = pPlayer.getTeam()
			if iTeam not in activeTeams:
				activeTeams.append(iTeam)

	activeTeams.sort()
	if map.getCustomMapOption(7) == 1 and len(activeTeams) == 2:
		bTeamStartsEnabled = True
		dice = gc.getGame().getMapRand()
		if dice.get(2, "Duel Pangaea Team Start Side") == 0:
			teamStartRegionMap[activeTeams[0]] = 0
			teamStartRegionMap[activeTeams[1]] = 3
		else:
			teamStartRegionMap[activeTeams[0]] = 3
			teamStartRegionMap[activeTeams[1]] = 0
		print "PY: Duel Pangaea team starts enabled:", teamStartRegionMap

class PangaeaHintedWorld:
	def generateSorensHintedPangaea(self):
		NiTextOut("Setting Plot Types (Python Pangaea) ...")
		global hinted_world
		hinted_world = HintedWorld(8,4)

		mapRand = CyGlobalContext().getGame().getMapRand()

		for y in range(hinted_world.h):
			for x in range(hinted_world.w):
				if x in (0, hinted_world.w-1) or y in (0, hinted_world.h-1):
					hinted_world.setValue(x,y,0)
				else:
					hinted_world.setValue(x,y,200 + mapRand.get(55, "Plot Types - Pangaea PYTHON"))

		hinted_world.setValue(1, 1 + mapRand.get(3, "Plot Types - Pangaea PYTHON"), mapRand.get(64, "Plot Types - Pangaea PYTHON"))
		hinted_world.setValue(2 + mapRand.get(2, "Plot Types - Pangaea PYTHON"), 1 + mapRand.get(3, "Plot Types - Pangaea PYTHON"), mapRand.get(64, "Plot Types - Pangaea PYTHON"))
		hinted_world.setValue(4 + mapRand.get(2, "Plot Types - Pangaea PYTHON"), 1 + mapRand.get(3, "Plot Types - Pangaea PYTHON"), mapRand.get(64, "Plot Types - Pangaea PYTHON"))
		hinted_world.setValue(6, 1 + mapRand.get(3, "Plot Types - Pangaea PYTHON"), mapRand.get(64, "Plot Types - Pangaea PYTHON"))
		if (mapRand.get(2, "Plot Types - Pangaea PYTHON") == 0):
			hinted_world.setValue(2, 1 + mapRand.get(3, "Plot Types - Pangaea PYTHON"), mapRand.get(64, "Plot Types - Pangaea PYTHON"))
		else:
			hinted_world.setValue(5, 1 + mapRand.get(3, "Plot Types - Pangaea PYTHON"), mapRand.get(64, "Plot Types - Pangaea PYTHON"))

		hinted_world.buildAllContinents()
		return hinted_world.generatePlotTypes(shift_plot_types=True)
	
	def generateAndysHintedPangaea(self):
		NiTextOut("Setting Plot Types (Python Pangaea Hinted) ...")
		global hinted_world
		hinted_world = HintedWorld(16,8)

		mapRand = CyGlobalContext().getGame().getMapRand()

		numBlocks = hinted_world.w * hinted_world.h
		numBlocksLand = int(numBlocks*0.33)
		cont = hinted_world.addContinent(numBlocksLand,mapRand.get(5, "Generate Plot Types PYTHON")+4,mapRand.get(3, "Generate Plot Types PYTHON")+2)
		if not cont:
			# Couldn't create continent! Reverting to Soren's Hinted Pangaea
			return self.generateSorensHintedPangaea()
		else:		
			for x in range(hinted_world.w):
				for y in (0, hinted_world.h - 1):
					hinted_world.setValue(x,y, 1) # force ocean at poles
			hinted_world.buildAllContinents()
			return hinted_world.generatePlotTypes(shift_plot_types=True)

class PangaeaMultilayeredFractal(CvMapGeneratorUtil.MultilayeredFractal):
	# Subclass. Only the controlling function overridden in this case.
	def generatePlotsByRegion(self, pangaea_type):
		# Sirian's MultilayeredFractal class, controlling function.
		# You -MUST- customize this function for each use of the class.
		#
		# The following grain matrix is specific to Pangaea.py
		sizekey = self.map.getWorldSize()
		sizevalues = {
			WorldSizeTypes.WORLDSIZE_DUEL:      3,
			WorldSizeTypes.WORLDSIZE_TINY:      3,
			WorldSizeTypes.WORLDSIZE_SMALL:     4,
			WorldSizeTypes.WORLDSIZE_STANDARD:  4,
			WorldSizeTypes.WORLDSIZE_LARGE:     4,
			WorldSizeTypes.WORLDSIZE_HUGE:      5
			}
		grain = sizevalues[sizekey]
		
		# Sea Level adjustment (from user input), limited to value of 5%.
		sea = self.gc.getSeaLevelInfo(self.map.getSeaLevel()).getSeaLevelChange()
		sea = min(sea, 5)
		sea = max(sea, -5)

		# The following regions are specific to Pangaea.py
		mainWestLon = 0.2
		mainEastLon = 0.8
		mainSouthLat = 0.2
		mainNorthLat = 0.8
		subcontinentDimension = 0.4
		bSouthwardShift = False

		# Define the three types.
		if pangaea_type == 2: # Pressed Polar
			numSubcontinents = 3
			# Place mainland near north or south pole?
			global polarShiftRoll
			polarShiftRoll = self.dice.get(2, "Shift - Pangaea PYTHON")
			if polarShiftRoll == 1:
				mainNorthLat += 0.175
				mainSouthLat += 0.175
				# Define potential subcontinent slots (regional definitions).
				# List values: [westLon, southLat, vertRange, horzRange, southShift]
				scValues = [[0.05, 0.375, 0.2, 0.0, 0],
				            [0.55, 0.375, 0.2, 0.0, 0],
				            [0.1, 0.225, 0.0, 0.15, 0],
				            [0.3, 0.225, 0.0, 0.15, 0]
				            ]
			else:
				mainNorthLat -= 0.175
				mainSouthLat -= 0.175
				# List values: [westLon, southLat, vertRange, horzRange, southShift]
				scValues = [[0.05, 0.025, 0.2, 0.0, 0],
				            [0.55, 0.025, 0.2, 0.0, 0],
				            [0.1, 0.375, 0.0, 0.15, 0],
				            [0.3, 0.375, 0.0, 0.15, 0]
				            ]
		elif pangaea_type == 1: # Pressed Equatorial
			# Define potential subcontinent slots (regional definitions).
			equRoll = self.dice.get(4, "Subcontinents - Pangaea PYTHON")
			if equRoll == 3: equRoll = 1 # 50% chance result = 1
			numSubcontinents = 2 + equRoll
			# List values: [westLon, southLat, vertRange, horzRange, southShift]
			scValues = [[0.05, 0.2, 0.2, 0.0, 0.0],
			            [0.55, 0.2, 0.2, 0.0, 0.0],
			            [0.2, 0.05, 0.0, 0.2, 0.0],
			            [0.2, 0.55, 0.0, 0.2, 0.0]
			            ]
		else: # Natural
			subcontinentDimension = 0.3
			# Shift mainland north or south?
			global shiftRoll
			shiftRoll = self.dice.get(2, "Shift - Pangaea PYTHON")
			if shiftRoll == 1:
				mainNorthLat += 0.075
				mainSouthLat += 0.075
			else:
				mainNorthLat -= 0.075
				mainSouthLat -= 0.075
				bSouthwardShift = True
			# Define potential subcontinent slots (regional definitions).
			numSubcontinents = 4 + self.dice.get(3, "Subcontinents - Pangaea PYTHON")
			# List values: [westLon, southLat, vertRange, horzRange, southShift]
			scValues = [[0.05, 0.575, 0.0, 0.0, 0.15],
			            [0.05, 0.275, 0.0, 0.0, 0.15],
			            [0.2, 0.175, 0.0, 0.0, 0.15],
			            [0.5, 0.175, 0.0, 0.0, 0.15],
			            [0.65, 0.575, 0.0, 0.0, 0.15],
			            [0.65, 0.275, 0.0, 0.0, 0.15],
			            [0.2, 0.675, 0.0, 0.0, 0.15],
			            [0.5, 0.675, 0.0, 0.0, 0.15]
			            ]

		# Generate the main land mass, first pass (to vary shape).
		mainWestX = int(self.iW * mainWestLon)
		mainEastX = int(self.iW * mainEastLon)
		mainNorthY = int(self.iH * mainNorthLat)
		mainSouthY = int(self.iH * mainSouthLat)
		mainWidth = mainEastX - mainWestX + 1
		mainHeight = mainNorthY - mainSouthY + 1
		
		mainWater = 55+sea

		self.generatePlotsInRegion(mainWater,
		                           mainWidth, mainHeight,
		                           mainWestX, mainSouthY,
		                           2, grain,
		                           self.iHorzFlags, self.iTerrainFlags,
		                           -1, -1,
		                           True, 15,
		                           2, False,
		                           False
		                           )

		# Second pass (to ensure cohesion).
		second_layerHeight = mainHeight/2
		second_layerWestX = mainWestX + mainWidth/10
		second_layerEastX = mainEastX - mainWidth/10
		second_layerWidth = second_layerEastX - second_layerWestX + 1
		second_layerNorthY = mainNorthY - mainHeight/4
		second_layerSouthY = mainSouthY + mainHeight/4

		second_layerWater = 60+sea
                
		self.generatePlotsInRegion(second_layerWater,
		                           second_layerWidth, second_layerHeight,
		                           second_layerWestX, second_layerSouthY,
		                           1, grain,
		                           self.iHorzFlags, self.iTerrainFlags,
		                           -1, -1,
		                           True, 15,
		                           2, False,
		                           False
		                           )

		# Add subcontinents.
		# Subcontinents can be akin to India/Alaska, Europe, or the East Indies.
		while numSubcontinents > 0:
			# Choose a slot for this subcontinent.
			if len(scValues) > 1:
				scIndex = self.dice.get(len(scValues), "Subcontinent Placement - Pangaea PYTHON")
			else:
				scIndex = 0
			[scWestLon, scSouthLat, scVertRange, scHorzRange, scSouthShift] = scValues[scIndex]
			scWidth = int(subcontinentDimension * self.iW)
			scHeight = int(subcontinentDimension * self.iH)
			scHorzShift = 0; scVertShift = 0
			if scHorzRange > 0.0:
				scHorzShift = self.dice.get(int(self.iW * scHorzRange), "Subcontinent Variance - Terra PYTHON")
			if scVertRange > 0.0:
				scVertShift = self.dice.get(int(self.iW * scVertRange), "Subcontinent Variance - Terra PYTHON")
			scWestX = int(self.iW * scWestLon) + scHorzShift
			scEastX = scWestX + scWidth
			if scEastX >= self.iW: # Trouble! Off the right hand edge!
				while scEastX >= self.iW:
					scWidth -= 1
					scEastX = scWestX + scWidth
			scSouthY = int(self.iH * scSouthLat) + scVertShift
			# Check for southward shift.
			if bSouthwardShift:
				scSouthY -= int(self.iH * scSouthShift)
			scNorthY = scSouthY + scHeight
			if scNorthY >= self.iH: # Trouble! Off the top edge!
				while scNorthY >= self.iH:
					scHeight -= 1
					scNorthY = scSouthY + scHeight

			scShape = self.dice.get(5, "Subcontinent Shape - Terra PYTHON")
			if scShape > 1: # Regular subcontinent.
				scWater = 55+sea; scGrain = 1; scRift = -1
			elif scShape == 1: # Irregular subcontinent.
				scWater = 66+sea; scGrain = 2; scRift = 2
			else: # scShape == 0, Archipelago subcontinent.
				scWater = 77+sea; scGrain = grain; scRift = -1
                
			self.generatePlotsInRegion(scWater,
			                           scWidth, scHeight,
			                           scWestX, scSouthY,
			                           scGrain, grain,
			                           self.iRoundFlags, self.iTerrainFlags,
			                           6, 6,
			                           True, 7,
			                           scRift, False,
			                           False
			                           )

			del scValues[scIndex]
			numSubcontinents -= 1

		# All regions have been processed. Plot Type generation completed.
		return self.wholeworldPlotTypes

'''
Regional Variables Key:

iWaterPercent,
iRegionWidth, iRegionHeight,
iRegionWestX, iRegionSouthY,
iRegionGrain, iRegionHillsGrain,
iRegionPlotFlags, iRegionTerrainFlags,
iRegionFracXExp, iRegionFracYExp,
bStrip, strip,
rift_grain, has_center_rift,
invert_heights
'''

def generatePlotTypes():
	NiTextOut("Setting Plot Types (Python Pangaea) ...")
	global pangaea_type
	gc = CyGlobalContext()
	mapgen = CyMapGenerator()
	map = CyMap()
	dice = gc.getGame().getMapRand()
	hinted_world = PangaeaHintedWorld()
	fractal_world = PangaeaMultilayeredFractal()

	# Get user input.
	userInputLandmass = map.getCustomMapOption(0)
	
	# Implement Pangaea by Type
	if userInputLandmass == 3: # Solid
		# Roll for type selection.
		typeRoll = dice.get(3, "PlotGen Chooser - Pangaea PYTHON")
		# Solid Shoreline cohesion check and catch - patched Dec 30, 2005 - Sirian
		# Error catching for non-cohesive results.
		cohesive = False
		while not cohesive:
			plotTypes = []
			if typeRoll == 2:
				plotTypes = hinted_world.generateAndysHintedPangaea()
			else:
				plotTypes = hinted_world.generateSorensHintedPangaea()
			mapgen.setPlotTypes(plotTypes)
			biggest_area = map.findBiggestArea(false)
			iTotalLandPlots = map.getLandPlots()
			iBiggestAreaPlots = biggest_area.getNumTiles()
			if iBiggestAreaPlots >= 0.9 * iTotalLandPlots:
				cohesive = True
		return plotTypes

	elif userInputLandmass == 2: # Pressed
		# Roll for type selection.
		typeRoll = dice.get(3, "PlotGen Chooser - Pangaea PYTHON")
		if typeRoll == 1:
			pangaea_type = 1
		else:
			pangaea_type = 2
		return fractal_world.generatePlotsByRegion(pangaea_type)
		
	elif userInputLandmass == 1: # Natural
		pangaea_type = 0
		return fractal_world.generatePlotsByRegion(pangaea_type)
		
	else: # Random
		global terrainRoll
		terrainRoll = dice.get(10, "PlotGen Chooser - Pangaea PYTHON")
		# 0-3 = Natural
		# 4 = Pressed, Equatorial
		# 5,6 = Pressed, Polar
		# 7,8 = Solid, Irregular
		# 9 = Solid, Round
		
		if terrainRoll > 6:
			# Solid Shoreline cohesion check and catch - patched Dec 30, 2005 - Sirian
			cohesive = False
			while not cohesive:
				plotTypes = []
				if terrainRoll == 9:
					plotTypes = hinted_world.generateAndysHintedPangaea()
				else:
					plotTypes = hinted_world.generateSorensHintedPangaea()
				mapgen.setPlotTypes(plotTypes)
				biggest_area = map.findBiggestArea(false)
				iTotalLandPlots = map.getLandPlots()
				iBiggestAreaPlots = biggest_area.getNumTiles()
				if iBiggestAreaPlots >= 0.9 * iTotalLandPlots:
					cohesive = True
			return plotTypes

		elif terrainRoll == 5 or terrainRoll == 6:
			pangaea_type = 2
			return fractal_world.generatePlotsByRegion(pangaea_type)
		elif terrainRoll == 4:
			pangaea_type = 1
			return fractal_world.generatePlotsByRegion(pangaea_type)
		else:
			pangaea_type = 0
			return fractal_world.generatePlotsByRegion(pangaea_type)

def generateTerrainTypes():
	# Run a check for cohesion failure.
	# If the largest land area contains less than 80% of the land (Natural/Pressed),
	# or less than 90% of the land (Solid), add a third layer of fractal terrain 
	# to try to link the main landmasses in to a true Pangaea.
	gc = CyGlobalContext()
	map = CyMap()
	dice = gc.getGame().getMapRand()
	iHorzFlags = CyFractal.FracVals.FRAC_WRAP_X + CyFractal.FracVals.FRAC_POLAR
	biggest_area = map.findBiggestArea(false)
	global terrainRoll
	userInputShoreline = map.getCustomMapOption(0)
	iTotalLandPlots = map.getLandPlots()
	iBiggestAreaPlots = biggest_area.getNumTiles()
	#print("Total Land: ", iTotalLandPlots, " Main Landmass Plots: ", iBiggestAreaPlots)
	if (userInputShoreline == 1 or userInputShoreline == 2 or (userInputShoreline == 0 and terrainRoll < 7)) and iBiggestAreaPlots < 0.8 * iTotalLandPlots:
		global pangaea_type
		print("Total Land: ", iTotalLandPlots, " Main Landmass Plots: ", iBiggestAreaPlots)
		print "Cohesion failure! Attempting to remedy..."
		#print("Pangaea Type: ", pangaea_type)
		iW = map.getGridWidth()
		iH = map.getGridHeight()
		iWestX = int(0.3 * iW)
		eastX = int(0.7 * iW)
		southLat = 0.4
		northLat = 0.6
		if pangaea_type == 0: # Natural
			global shiftRoll
			#print("Shift Roll: ", shiftRoll)
			if shiftRoll == 1:
				southLat += 0.075
				northLat += 0.075
			else:
				southLat -= 0.075
				northLat -= 0.075
		elif pangaea_type == 2: # Pressed Polar
			global polarShiftRoll
			#print("Polar Shift Roll: ", polarShiftRoll)
			if polarShiftRoll == 1:
				southLat += 0.175
				northLat += 0.175
			else:
				southLat -= 0.175
				northLat -= 0.175
		else: # Pressed Equatorial
			pass
		iSouthY = int(southLat * iH)
		northY = int(northLat * iH)
		iRegionWidth = eastX - iWestX + 1
		iRegionHeight = northY - iSouthY + 1
		
		# Init the plot types array and the regional fractals
		plotTypes = [] # reinit the array for each pass
		plotTypes = [PlotTypes.PLOT_OCEAN] * (iRegionWidth*iRegionHeight)
		regionContinentsFrac = CyFractal()
		regionHillsFrac = CyFractal()
		regionPeaksFrac = CyFractal()
		regionContinentsFrac.fracInit(iRegionWidth, iRegionHeight, 1, dice, iHorzFlags, 7, 5)
		regionHillsFrac.fracInit(iRegionWidth, iRegionHeight, 3, dice, iHorzFlags, 7, 5)
		regionPeaksFrac.fracInit(iRegionWidth, iRegionHeight, 4, dice, iHorzFlags, 7, 5)

		iWaterThreshold = regionContinentsFrac.getHeightFromPercent(40)
		iHillsBottom1 = regionHillsFrac.getHeightFromPercent(20)
		iHillsTop1 = regionHillsFrac.getHeightFromPercent(30)
		iHillsBottom2 = regionHillsFrac.getHeightFromPercent(70)
		iHillsTop2 = regionHillsFrac.getHeightFromPercent(80)
		iPeakThreshold = regionPeaksFrac.getHeightFromPercent(25)

		# Loop through the region's plots
		for x in range(iRegionWidth):
			for y in range(iRegionHeight):
				i = y*iRegionWidth + x
				val = regionContinentsFrac.getHeight(x,y)
				if val <= iWaterThreshold: pass
				else:
					hillVal = regionHillsFrac.getHeight(x,y)
					if ((hillVal >= iHillsBottom1 and hillVal <= iHillsTop1) or (hillVal >= iHillsBottom2 and hillVal <= iHillsTop2)):
						peakVal = regionPeaksFrac.getHeight(x,y)
						if (peakVal <= iPeakThreshold):
							plotTypes[i] = PlotTypes.PLOT_PEAK
						else:
							plotTypes[i] = PlotTypes.PLOT_HILLS
					else:
						plotTypes[i] = PlotTypes.PLOT_LAND

		for x in range(iRegionWidth):
			wholeworldX = x + iWestX
			for y in range(iRegionHeight):
				i = y*iRegionWidth + x
				if plotTypes[i] == PlotTypes.PLOT_OCEAN: continue # Not merging water!
				wholeworldY = y + iSouthY
				# print("Changing water plot at ", wholeworldX, wholeworldY, " to ", plotTypes[i])
				iWorld = wholeworldY*iW + wholeworldX
				pPlot = map.plotByIndex(iWorld)
				if pPlot.isWater():	# Only merging new land plots over old water plots.
					pPlot.setPlotType(plotTypes[i], true, true)

		# Smooth any graphical glitches these changes may have produced.
		map.recalculateAreas()

	# Now generate Terrain.
	NiTextOut("Generating Terrain (Python Pangaea) ...")
	terraingen = TerrainGenerator()
	terrainTypes = terraingen.generateTerrain()
	return terrainTypes

def addFeatures():
	NiTextOut("Adding Features (Python Pangaea) ...")
	featuregen = FeatureGenerator()
	featuregen.addFeatures()
	return 0

def _get_main_landmass_x_bounds():
	map = CyMap()
	biggest_area = map.findBiggestArea(False)
	iArea = biggest_area.getID()
	iW = map.getGridWidth()
	iH = map.getGridHeight()
	iMinX = iW
	iMaxX = -1

	for x in range(iW):
		for y in range(iH):
			pPlot = map.plot(x, y)
			if pPlot.isWater(): continue
			if pPlot.getArea() != iArea: continue
			if x < iMinX: iMinX = x
			if x > iMaxX: iMaxX = x

	if iMaxX < iMinX:
		return (0, iW - 1)

	return (iMinX, iMaxX)

def _get_team_start_bounds(iRegion):
	iMainMinX, iMainMaxX = _get_main_landmass_x_bounds()
	iQuarterWidth = (iMainMaxX - iMainMinX + 1) / 4
	if iQuarterWidth < 1:
		iQuarterWidth = 1

	iWestX = iMainMinX + iRegion * iQuarterWidth
	if iRegion == 3:
		iEastX = iMainMaxX
	else:
		iEastX = iMainMinX + (iRegion + 1) * iQuarterWidth - 1

	return (iWestX, iEastX)

def _count_adjacent_water_tiles(map, x, y):
	iWaterCount = 0
	iW = map.getGridWidth()
	iH = map.getGridHeight()

	for dx in range(-1, 2):
		for dy in range(-1, 2):
			if dx == 0 and dy == 0: continue
			adjX = x + dx
			adjY = y + dy
			if getWrapX():
				if adjX < 0: adjX = iW - 1
				elif adjX >= iW: adjX = 0
			if getWrapY():
				if adjY < 0: adjY = iH - 1
				elif adjY >= iH: adjY = 0
			if adjX < 0 or adjX >= iW: continue
			if adjY < 0 or adjY >= iH: continue
			if map.plot(adjX, adjY).isWater():
				iWaterCount += 1

	return iWaterCount

def _is_start_too_coastal(map, pPlot, playerID, context):
	iWaterCount = _count_adjacent_water_tiles(map, pPlot.getX(), pPlot.getY())
	if iWaterCount > START_MAX_ADJACENT_WATER_TILES:
		print "PY: Duel Pangaea rejected %s start for player %d at (%d, %d): %d adjacent water tiles" % (context, playerID, pPlot.getX(), pPlot.getY(), iWaterCount)
		return True
	return False

def _is_valid_duel_start_plot(map, pPlot, bRequireCoast, playerID, context):
	global isTeamGame

	if pPlot.isNone(): return False
	if pPlot.isWater() or pPlot.isPeak(): return False
	if pPlot.getArea() != map.findBiggestArea(False).getID(): return False
	if _is_start_too_coastal(map, pPlot, playerID, context): return False
	if bRequireCoast:
		pWaterArea = pPlot.waterArea()
		if pWaterArea.isNone(): return False
		if pWaterArea.isLake(): return False
	return True

def _is_valid_cached_team_start(iPlayer, iPlot):
	gc = CyGlobalContext()
	map = CyMap()
	pPlayer = gc.getPlayer(iPlayer)
	iTeam = pPlayer.getTeam()
	if not teamStartRegionMap.has_key(iTeam):
		return False

	pPlot = map.plotByIndex(iPlot)
	if pPlot.isNone(): return False
	if not _is_valid_duel_start_plot(map, pPlot, False, iPlayer, "cached"): return False

	iWestX, iEastX = _get_team_start_bounds(teamStartRegionMap[iTeam])
	if pPlot.getX() < iWestX or pPlot.getX() > iEastX:
		return False

	return True

def _assign_all_team_starting_plots():
	global bTeamStartsEnabled
	global teamStartRegionMap

	gc = CyGlobalContext()
	map = CyMap()
	iH = map.getGridHeight()

	teamPlayersMap = {}
	for iPlayer in range(gc.getMAX_CIV_PLAYERS()):
		pPlayer = gc.getPlayer(iPlayer)
		if pPlayer.isEverAlive():
			iTeam = pPlayer.getTeam()
			if not teamPlayersMap.has_key(iTeam):
				teamPlayersMap[iTeam] = []
			teamPlayersMap[iTeam].append(iPlayer)

	sortedTeams = teamPlayersMap.keys()
	sortedTeams.sort()
	assignments = {}
	assignedPlots = []

	for iTeam in sortedTeams:
		if not teamStartRegionMap.has_key(iTeam):
			bTeamStartsEnabled = False
			return None

		iWestX, iEastX = _get_team_start_bounds(teamStartRegionMap[iTeam])
		teamPlayers = teamPlayersMap[iTeam]
		teamPlayers.sort()

		for iPlayer in teamPlayers:
			player = gc.getPlayer(iPlayer)
			player.AI_updateFoundValues(True)
			bestPlot = None
			bestValue = -1

			searchCoast = [True, False]
			if not isTeamGame:
				searchCoast = [False]

			for bRequireCoast in searchCoast:
				currentMinDist = 10
				while currentMinDist >= 1 and bestPlot is None:
					for x in range(iWestX, iEastX + 1):
						for y in range(iH):
							pPlot = map.plot(x, y)
							if not _is_valid_duel_start_plot(map, pPlot, bRequireCoast, iPlayer, "team candidate"): continue
							if pPlot.isStartingPlot(): continue

							tooClose = False
							for (ax, ay) in assignedPlots:
								if plotDistance(x, y, ax, ay) < currentMinDist:
									tooClose = True
									break
							if tooClose: continue

							iValue = pPlot.getFoundValue(iPlayer)
							if iValue > bestValue:
								bestValue = iValue
								bestPlot = pPlot
					currentMinDist -= 1
				if bestPlot is not None:
					break

			if bestPlot is None:
				print "PY: Duel Pangaea failed team start assignment for player %d" % iPlayer
				bTeamStartsEnabled = False
				return None

			assignments[iPlayer] = map.plotNum(bestPlot.getX(), bestPlot.getY())
			assignedPlots.append((bestPlot.getX(), bestPlot.getY()))

	return assignments
	
def findStartingPlot(argsList):
	[playerID] = argsList
	global _TEAM_START_PLOT_MAP
	gc = CyGlobalContext()
	pPlayer = gc.getPlayer(playerID)
	iPlayerTeam = pPlayer.getTeam()
	biggestAreaID = CyMap().findBiggestArea(False).getID()
	iTeamStartRegion = -1
	iMainMinX = 0
	iMainMaxX = 0
	iQuarterWidth = 0

	if bTeamStartsEnabled and teamStartRegionMap.has_key(iPlayerTeam):
		iTeamStartRegion = teamStartRegionMap[iPlayerTeam]
		iMainMinX, iMainMaxX = _get_main_landmass_x_bounds()
		iQuarterWidth = (iMainMaxX - iMainMinX + 1) / 4
		if iQuarterWidth < 1:
			iQuarterWidth = 1

	def isValid(playerID, x, y):
		global isTeamGame
		global bTeamStartsEnabled
		global teamStartRegionMap
		map = CyMap()
		pPlot = map.plot(x, y)

		if (pPlot.getArea() != biggestAreaID):
			return false
		if pPlot.isWater() or pPlot.isPeak():
			return false
		if _is_start_too_coastal(map, pPlot, playerID, "default"):
			return false

		if iTeamStartRegion != -1:
			iWestX = iMainMinX + iTeamStartRegion * iQuarterWidth
			if iTeamStartRegion == 3:
				iEastX = iMainMaxX
			else:
				iEastX = iMainMinX + (iTeamStartRegion + 1) * iQuarterWidth - 1
			if x < iWestX or x > iEastX:
				return false

		if isTeamGame:
			pWaterArea = pPlot.waterArea()
			if (pWaterArea.isNone()):
				return false
			return not pWaterArea.isLake()
		else:
			return true

	def isDefaultValid(playerID, x, y):
		global isTeamGame
		map = CyMap()
		pPlot = map.plot(x, y)

		if (pPlot.getArea() != biggestAreaID):
			return false
		if pPlot.isWater() or pPlot.isPeak():
			return false
		if _is_start_too_coastal(map, pPlot, playerID, "fallback"):
			return false

		if isTeamGame:
			pWaterArea = pPlot.waterArea()
			if (pWaterArea.isNone()):
				return false
			return not pWaterArea.isLake()
		else:
			return true

	if bTeamStartsEnabled and teamStartRegionMap.has_key(iPlayerTeam):
		if _TEAM_START_PLOT_MAP is None:
			_TEAM_START_PLOT_MAP = _assign_all_team_starting_plots()
			if _TEAM_START_PLOT_MAP is None:
				return CvMapGeneratorUtil.findStartingPlot(playerID, isDefaultValid)
		iPlot = _TEAM_START_PLOT_MAP.get(playerID, -1)
		if iPlot != -1:
			if _is_valid_cached_team_start(playerID, iPlot):
				return iPlot
			_TEAM_START_PLOT_MAP = _assign_all_team_starting_plots()
			if _TEAM_START_PLOT_MAP is not None:
				iPlot = _TEAM_START_PLOT_MAP.get(playerID, -1)
				if iPlot != -1:
					return iPlot
	
	return CvMapGeneratorUtil.findStartingPlot(playerID, isValid)

def normalizeStartingPlotLocations():
	if bTeamStartsEnabled:
		return None
	CyPythonMgr().allowDefaultImpl()


class ResourceManager:
	def __init__(self, map_obj, gc, dice):
		self.map = map_obj
		self.gc = gc
		self.dice = dice
		self.engine = CyEngine()
		self.iW = map_obj.getGridWidth()
		self.iH = map_obj.getGridHeight()

	def _bonus_id(self, name):
		return self.gc.getInfoTypeForString(name)

	def _bonus_name_from_id(self, iBonus):
		return self.gc.getBonusInfo(iBonus).getType()

	def _debug_sign(self, pPlot, msg):
		global bDebugSignsEnabled

		if not bDebugSignsEnabled: return
		if pPlot is None: return
		if pPlot.isNone(): return
		self.engine.addSign(pPlot, -1, msg)

	def swap_resources(self, target_name, replace_name):
		iTarget = self._bonus_id(target_name)
		iReplace = -1
		if replace_name is not None:
			iReplace = self._bonus_id(replace_name)

		for i in range(self.map.numPlots()):
			pPlot = self.map.plotByIndex(i)
			if pPlot.getBonusType(-1) == iTarget:
				pPlot.setBonusType(iReplace)

	def _shuffle_list(self, source_list, log_label):
		shuffled = []
		for item in source_list:
			shuffled.append(item)

		for i in range(len(shuffled)):
			j = self.dice.get(len(shuffled), log_label)
			temp = shuffled[i]
			shuffled[i] = shuffled[j]
			shuffled[j] = temp

		return shuffled

	def _get_area_id_for_region_label(self, label):
		global bTeamPlacement
		global teamRegionMap
		global teamAreaMap

		if bTeamPlacement and len(teamAreaMap) == 0:
			_resolve_team_areas()

		for iTeam in teamRegionMap.keys():
			if teamRegionMap[iTeam] == label:
				if teamAreaMap.has_key(iTeam):
					return teamAreaMap[iTeam]

		return _get_dominant_area_for_region(label, {})

	def _get_player_count_for_region(self, region):
		global teamRegionMap

		if type(region) == type("") or type(region) == type(u""):
			for iTeam in teamRegionMap.keys():
				if teamRegionMap[iTeam] == region:
					iCount = 0
					for iPlayer in range(self.gc.getMAX_CIV_PLAYERS()):
						pPlayer = self.gc.getPlayer(iPlayer)
						if pPlayer.isEverAlive() and pPlayer.getTeam() == iTeam:
							iCount += 1
					if iCount > 0:
						return iCount

		return self.gc.getGame().countCivPlayersEverAlive()

	def _get_player_count_for_team(self, iTeam):
		iCount = 0
		for iPlayer in range(self.gc.getMAX_CIV_PLAYERS()):
			pPlayer = self.gc.getPlayer(iPlayer)
			if pPlayer.isEverAlive() and pPlayer.getTeam() == iTeam:
				iCount += 1
		return iCount

	def _get_team_region_plots(self, iTeam):
		global teamRegionMap
		global teamAreaMap
		global _THEM_REGION_RECTS

		plots = []
		if not teamRegionMap.has_key(iTeam):
			return plots

		label = teamRegionMap[iTeam]
		regionMasks = _THEM_REGION_RECTS.get(label, [])
		iArea = -1
		if teamAreaMap.has_key(iTeam):
			iArea = teamAreaMap[iTeam]

		for regionMask in regionMasks:
			iWestX, iSouthY, iWidth, iHeight = regionMaskManager.getRegionMaskBounds(regionMask, self.iW, self.iH)
			for x in range(iWestX, iWestX + iWidth):
				for y in range(iSouthY, iSouthY + iHeight):
					if x < 0 or x >= self.iW: continue
					if y < 0 or y >= self.iH: continue
					if not regionMaskManager.plotInRegionMask(regionMask, x, y, self.iW, self.iH): continue
					pPlot = self.map.plot(x, y)
					if pPlot.isNone(): continue
					if iArea != -1 and not pPlot.isWater():
						if pPlot.getArea() != iArea: continue
					plots.append(pPlot)

		return plots

	def _get_team_start_radius_plots(self, iTeam, radius):
		plots = []
		used = {}

		if radius < 0:
			radius = 0

		for iPlayer in range(self.gc.getMAX_CIV_PLAYERS()):
			pPlayer = self.gc.getPlayer(iPlayer)
			if pPlayer.isEverAlive() and pPlayer.getTeam() == iTeam:
				pStart = pPlayer.getStartingPlot()
				if pStart and not pStart.isNone():
					sx = pStart.getX()
					sy = pStart.getY()
					for dx in range(-radius, radius + 1):
						for dy in range(-radius, radius + 1):
							nx = sx + dx
							ny = sy + dy
							if nx >= 0 and nx < self.iW and ny >= 0 and ny < self.iH:
								if plotDistance(sx, sy, nx, ny) <= radius:
									key = ny * self.iW + nx
									if not used.has_key(key):
										pPlot = self.map.plot(nx, ny)
										if not pPlot.isNone():
											used[key] = 1
											plots.append(pPlot)

		return plots

	def _get_region_plots(self, region):
		plots = []

		if hasattr(region, "getID"):
			iArea = region.getID()
			for i in range(self.map.numPlots()):
				pPlot = self.map.plotByIndex(i)
				if pPlot.getArea() == iArea:
					plots.append(pPlot)
		elif type(region) == type(0):
			for i in range(self.map.numPlots()):
				pPlot = self.map.plotByIndex(i)
				if pPlot.getArea() == region:
					plots.append(pPlot)
		elif type(region) == type("") or type(region) == type(u""):
			iArea = self._get_area_id_for_region_label(region)
			if iArea != -1:
				for i in range(self.map.numPlots()):
					pPlot = self.map.plotByIndex(i)
					if pPlot.getArea() == iArea:
						plots.append(pPlot)
			if len(plots) == 0:
				iArea = _get_dominant_area_for_region(region, {})
				if iArea != -1:
					for i in range(self.map.numPlots()):
						pPlot = self.map.plotByIndex(i)
						if pPlot.getArea() == iArea:
							plots.append(pPlot)
		else:
			for item in region:
				pPlot = None
				if type(item) == type(()):
					if len(item) >= 2:
						pPlot = self.map.plot(item[0], item[1])
				else:
					pPlot = item
				if pPlot is None: continue
				if pPlot.isNone(): continue
				plots.append(pPlot)

		return plots

	def _get_adjacent_water_plots(self, land_plots):
		waterPlots = []
		seen = {}
		for pLand in land_plots:
			x = pLand.getX()
			y = pLand.getY()
			for dx in range(-1, 2):
				for dy in range(-1, 2):
					if dx == 0 and dy == 0: continue
					iX = x + dx
					iY = y + dy
					if iX < 0 or iX >= self.iW: continue
					if iY < 0 or iY >= self.iH: continue
					pPlot = self.map.plot(iX, iY)
					if pPlot.isNone(): continue
					if not pPlot.isWater(): continue
					iPlot = self.map.plotNum(iX, iY)
					if seen.has_key(iPlot): continue
					seen[iPlot] = 1
					waterPlots.append(pPlot)
		return waterPlots

	def _get_region_plots_for_bonus(self, region, iBonus):
		region_plots = self._get_region_plots(region)
		if self._bonus_is_water(iBonus):
			return self._get_adjacent_water_plots(region_plots)
		return region_plots

	def _bonus_ids_from_names(self, bonusNames):
		bonusIDs = []
		for bonusName in bonusNames:
			bonusIDs.append(self._bonus_id(bonusName))
		return bonusIDs

	def _present_bonus_types(self, region_plots, bonusIDs):
		wanted = {}
		for iBonus in bonusIDs:
			wanted[iBonus] = 1

		present = {}
		for pPlot in region_plots:
			iBonus = pPlot.getBonusType(-1)
			if wanted.has_key(iBonus):
				present[iBonus] = 1

		return present.keys()

	def _start_plot_lookup(self):
		startLookup = {}
		for i in range(self.gc.getMAX_CIV_PLAYERS()):
			player = self.gc.getPlayer(i)
			if player.isEverAlive():
				pStart = player.getStartingPlot()
				if pStart and not pStart.isNone():
					startLookup[(pStart.getX(), pStart.getY())] = 1
		return startLookup

	def _is_player_start_plot(self, pPlot, startLookup):
		if pPlot.isStartingPlot():
			return True
		return startLookup.has_key((pPlot.getX(), pPlot.getY()))

	def _valid_bonus_plots(self, region_plots, iBonus):
		validPlots = []
		startLookup = self._start_plot_lookup()
		for pPlot in region_plots:
			if pPlot.getBonusType(-1) != -1: continue
			if self._is_player_start_plot(pPlot, startLookup): continue
			if not pPlot.canHaveBonus(iBonus, True): continue
			validPlots.append(pPlot)
		return validPlots

	def _bonus_matches_plot_type(self, pPlot, iBonus):
		bonusInfo = self.gc.getBonusInfo(iBonus)

		if self._bonus_is_water(iBonus):
			return pPlot.isWater()

		if pPlot.isWater() or pPlot.isPeak():
			return False

		if pPlot.isHills():
			return bonusInfo.isHills()

		return bonusInfo.isFlatlands()

	def _bonus_is_water(self, iBonus):
		bonusInfo = self.gc.getBonusInfo(iBonus)
		iCoast = self.gc.getInfoTypeForString("TERRAIN_COAST")
		iOcean = self.gc.getInfoTypeForString("TERRAIN_OCEAN")

		if iCoast != -1:
			if bonusInfo.isTerrain(iCoast):
				return True
		if iOcean != -1:
			if bonusInfo.isTerrain(iOcean):
				return True
		return False

	def _fallback_bonus_plots(self, region_plots, iBonus, bMatchPlotType):
		bWaterBonus = self._bonus_is_water(iBonus)
		fallbackPlots = []
		startLookup = self._start_plot_lookup()
		for pPlot in region_plots:
			if pPlot.getBonusType(-1) != -1: continue
			if self._is_player_start_plot(pPlot, startLookup): continue
			if bMatchPlotType:
				if not self._bonus_matches_plot_type(pPlot, iBonus): continue
			else:
				if bWaterBonus:
					if not pPlot.isWater(): continue
				else:
					if pPlot.isWater() or pPlot.isPeak(): continue
			fallbackPlots.append(pPlot)
		return fallbackPlots

	def _is_bonus_appropriate_for_plot(self, iBonus, pPlot):
		bonusInfo = self.gc.getBonusInfo(iBonus)

		if pPlot.isHills():
			if not bonusInfo.isHills(): return False
		else:
			if not bonusInfo.isFlatlands(): return False

		if not bonusInfo.isTerrain(pPlot.getTerrainType()):
			return False

		iFeature = pPlot.getFeatureType()
		if iFeature != -1:
			if not bonusInfo.isFeature(iFeature):
				return False

		return True

	def _is_bonus_appropriate_after_feature_clear(self, iBonus, pPlot):
		bonusInfo = self.gc.getBonusInfo(iBonus)

		if pPlot.isHills():
			if not bonusInfo.isHills(): return False
		else:
			if not bonusInfo.isFlatlands(): return False

		if not bonusInfo.isTerrain(pPlot.getTerrainType()):
			return False

		iFeature = pPlot.getFeatureType()
		if iFeature == -1:
			return True

		iFloodplains = self.gc.getInfoTypeForString("FEATURE_FLOOD_PLAINS")
		if iFeature == iFloodplains:
			return False

		return True

	def place_bonus_in_radius(self, bonus_list, iTargetCount, iCopies, radius):
		if iTargetCount < 1: iTargetCount = 1
		if iCopies < 1: iCopies = 1

		ids = []
		for b in bonus_list:
			ids.append(self._bonus_id(b))

		players = []
		startLookup = self._start_plot_lookup()
		for i in range(self.gc.getMAX_CIV_PLAYERS()):
			player = self.gc.getPlayer(i)
			if player.isEverAlive():
				pStart = player.getStartingPlot()
				if pStart and not pStart.isNone():
					players.append((player.getID(), pStart.getX(), pStart.getY(), pStart.getArea()))

		for (pid, sx, sy, iStartArea) in players:
			present = {}

			for dx in range(-radius, radius + 1):
				for dy in range(-radius, radius + 1):
					nx = sx + dx
					ny = sy + dy
					if nx >= 0 and nx < self.iW and ny >= 0 and ny < self.iH:
						if plotDistance(sx, sy, nx, ny) <= radius:
							pPlot = self.map.plot(nx, ny)
							if pPlot.getArea() != iStartArea: continue
							iBonus = pPlot.getBonusType(TeamTypes.NO_TEAM)
							if iBonus in ids:
								present[iBonus] = 1

			iPresent = len(present.keys())
			if iPresent >= iTargetCount:
				print "THem radius bonus skipped player %d. Found %d existing bonus types" % (pid, iPresent)
				continue

			missing_ids = []
			for iBonus in ids:
				if not present.has_key(iBonus):
					missing_ids.append(iBonus)

			missing_ids = self._shuffle_list(missing_ids, "THem Radius Bonus Type")
			iNeededTypes = iTargetCount - iPresent
			if iNeededTypes > len(missing_ids): iNeededTypes = len(missing_ids)

			for iType in range(iNeededTypes):
				chosen_id = missing_ids[iType]
				placed = 0

				for iCopy in range(iCopies):
					tier1_plots = []
					for dx in range(-radius, radius + 1):
						for dy in range(-radius, radius + 1):
							nx = sx + dx
							ny = sy + dy
							if nx >= 0 and nx < self.iW and ny >= 0 and ny < self.iH:
								if plotDistance(sx, sy, nx, ny) <= radius:
									pPlot = self.map.plot(nx, ny)
									if pPlot.getArea() != iStartArea: continue
									if self._is_player_start_plot(pPlot, startLookup) or pPlot.getBonusType(-1) != -1: continue
									if pPlot.isWater() or pPlot.isPeak(): continue

									if self._is_bonus_appropriate_for_plot(chosen_id, pPlot):
										tier1_plots.append(pPlot)

					target_plot = None
					if len(tier1_plots) > 0:
						target_plot = tier1_plots[self.dice.get(len(tier1_plots), "THem Radius T1")]
					else:
						emergency_plots = []
						clear_feature_plots = []
						for dx in range(-radius, radius + 1):
							for dy in range(-radius, radius + 1):
								nx = sx + dx
								ny = sy + dy
								if nx >= 0 and nx < self.iW and ny >= 0 and ny < self.iH:
									if plotDistance(sx, sy, nx, ny) <= radius:
										pPlot = self.map.plot(nx, ny)
										if pPlot.getArea() != iStartArea: continue
										if not pPlot.isWater() and not pPlot.isPeak() and not self._is_player_start_plot(pPlot, startLookup):
											if pPlot.getBonusType(-1) == -1:
												if self._is_bonus_appropriate_after_feature_clear(chosen_id, pPlot):
													if pPlot.getFeatureType() == -1:
														emergency_plots.append(pPlot)
													else:
														clear_feature_plots.append(pPlot)

						if len(emergency_plots) > 0:
							target_plot = emergency_plots[self.dice.get(len(emergency_plots), "THem Radius Emergency")]
						elif len(clear_feature_plots) > 0:
							target_plot = clear_feature_plots[self.dice.get(len(clear_feature_plots), "THem Radius Clear Feature")]

					if target_plot:
						iFeature = target_plot.getFeatureType()
						if iFeature != -1:
							if not self.gc.getBonusInfo(chosen_id).isFeature(iFeature):
								target_plot.setFeatureType(FeatureTypes.NO_FEATURE, -1)
						target_plot.setBonusType(chosen_id)
						bonus_name = self.gc.getBonusInfo(chosen_id).getType()
						self._debug_sign(target_plot, "THem radius " + bonus_name + " P" + str(pid))
						print "THem radius placed %s for player %d at (%d, %d)" % (bonus_name, pid, target_plot.getX(), target_plot.getY())
						placed += 1

				if placed < iCopies:
					print "THem radius placed only %d of %d copies for player %d" % (placed, iCopies, pid)

	def ensure_bonus_per_grid(self, bonusNames, iGridSize):
		if iGridSize <= 0:
			return

		bonusIDs = self._bonus_ids_from_names(bonusNames)
		bonusLookup = {}
		for iBonus in bonusIDs:
			bonusLookup[iBonus] = 1

		startLookup = self._start_plot_lookup()
		iBlocksChecked = 0
		iBlocksSatisfied = 0
		iPlaced = 0
		iBlocked = 0

		for xMin in range(0, self.iW, iGridSize):
			for yMin in range(0, self.iH, iGridSize):
				iBlocksChecked += 1
				xMax = xMin + iGridSize
				yMax = yMin + iGridSize
				if xMax > self.iW: xMax = self.iW
				if yMax > self.iH: yMax = self.iH

				iExisting = 0
				plots = []
				for x in range(xMin, xMax):
					for y in range(yMin, yMax):
						pPlot = self.map.plot(x, y)
						if bonusLookup.has_key(pPlot.getBonusType(-1)):
							iExisting += 1
						plots.append(pPlot)

				if iExisting > 0:
					iBlocksSatisfied += 1
					continue

				plots = self._shuffle_list(plots, "THem Map BFC Shuffle")
				shuffledBonusIDs = self._shuffle_list(bonusIDs, "THem Map BFC Bonus Shuffle")
				bPlaced = False
				for pPlot in plots:
					if pPlot.getBonusType(-1) != -1: continue
					if pPlot.isWater() or pPlot.isPeak(): continue
					if self._is_player_start_plot(pPlot, startLookup): continue
					for iBonus in shuffledBonusIDs:
						if pPlot.canHaveBonus(iBonus, True):
							pPlot.setBonusType(iBonus)
							self._debug_sign(pPlot, "THem BFC " + self._bonus_name_from_id(iBonus))
							iPlaced += 1
							bPlaced = True
							break
					if bPlaced:
						break

				if not bPlaced:
					iBlocked += 1

		print "THem map BFC scan: checked %d blocks, satisfied %d, placed %d, blocked %d" % (iBlocksChecked, iBlocksSatisfied, iPlaced, iBlocked)

	def place_bonus_in_BFC(self, bonusNames, iTargetCount, bCheckExisting):
		if iTargetCount <= 0:
			return

		bonusIDs = self._bonus_ids_from_names(bonusNames)
		iPlains = self.gc.getInfoTypeForString("TERRAIN_PLAINS")
		iFloodplains = self.gc.getInfoTypeForString("FEATURE_FLOOD_PLAINS")

		bfcOffsets = []
		for dx in range(-2, 3):
			for dy in range(-2, 3):
				if dx == 0 and dy == 0: continue
				if abs(dx) == 2 and abs(dy) == 2: continue
				bfcOffsets.append((dx, dy))

		for iPlayer in range(self.gc.getMAX_CIV_PLAYERS()):
			pPlayer = self.gc.getPlayer(iPlayer)
			if not pPlayer.isEverAlive(): continue
			pStart = pPlayer.getStartingPlot()
			if pStart is None: continue
			if pStart.isNone(): continue
			iStartX = pStart.getX()
			iStartY = pStart.getY()
			iStartArea = pStart.getArea()

			iExisting = 0
			if bCheckExisting:
				for dx, dy in bfcOffsets:
					x = iStartX + dx
					y = iStartY + dy
					if x < 0 or x >= self.iW: continue
					if y < 0 or y >= self.iH: continue
					pPlot = self.map.plot(x, y)
					if abs(pPlot.getX() - iStartX) == 2 and abs(pPlot.getY() - iStartY) == 2: continue
					if pPlot.getArea() != iStartArea: continue
					if pPlot.isStartingPlot(): continue
					if pPlot.getBonusType(-1) in bonusIDs:
						iExisting += 1

			iNeeded = iTargetCount - iExisting
			for i in range(iNeeded):
				shuffledBonusIDs = self._shuffle_list(bonusIDs, "BFC Bonus Shuffle")
				bPlaced = False

				for iBonus in shuffledBonusIDs:
					validPlots = []
					for dx, dy in bfcOffsets:
						x = iStartX + dx
						y = iStartY + dy
						if x < 0 or x >= self.iW: continue
						if y < 0 or y >= self.iH: continue
						pPlot = self.map.plot(x, y)
						if abs(pPlot.getX() - iStartX) == 2 and abs(pPlot.getY() - iStartY) == 2: continue
						if pPlot.getArea() != iStartArea: continue
						if pPlot.isStartingPlot(): continue
						if pPlot.getBonusType(-1) != -1: continue
						if pPlot.isWater() or pPlot.isPeak(): continue
						if self._is_bonus_appropriate_for_plot(iBonus, pPlot):
							validPlots.append(pPlot)

					if len(validPlots) > 0:
						pTarget = validPlots[self.dice.get(len(validPlots), "BFC Plot")]
						iFeature = pTarget.getFeatureType()
						if iFeature != -1 and iFeature != iFloodplains:
							if not pTarget.canHaveBonus(iBonus, True):
								pTarget.setFeatureType(FeatureTypes.NO_FEATURE, -1)
						pTarget.setBonusType(iBonus)
						self._debug_sign(pTarget, "THem BFC P%d %s" % (iPlayer, self._bonus_name_from_id(iBonus)))
						bPlaced = True
						break

				if not bPlaced:
					emergencyPlots = []
					for dx, dy in bfcOffsets:
						x = iStartX + dx
						y = iStartY + dy
						if x < 0 or x >= self.iW: continue
						if y < 0 or y >= self.iH: continue
						pPlot = self.map.plot(x, y)
						if abs(pPlot.getX() - iStartX) == 2 and abs(pPlot.getY() - iStartY) == 2: continue
						if pPlot.getArea() != iStartArea: continue
						if pPlot.isStartingPlot(): continue
						if pPlot.getBonusType(-1) != -1: continue
						if pPlot.isWater() or pPlot.isPeak(): continue
						if pPlot.calculateNatureYield(YieldTypes.YIELD_FOOD, TeamTypes.NO_TEAM, False) == 0:
							emergencyPlots.append(pPlot)
						elif pPlot.getFeatureType() == iFloodplains:
							emergencyPlots.append(pPlot)

					if len(emergencyPlots) > 0:
						pTarget = emergencyPlots[self.dice.get(len(emergencyPlots), "BFC Emergency Plot")]
						pTarget.setPlotType(PlotTypes.PLOT_LAND, True, True)
						pTarget.setTerrainType(iPlains, True, True)
						pTarget.setFeatureType(FeatureTypes.NO_FEATURE, -1)

						for iBonus in shuffledBonusIDs:
							if self._is_bonus_appropriate_for_plot(iBonus, pTarget):
								pTarget.setBonusType(iBonus)
								self._debug_sign(pTarget, "THem emergency BFC P%d %s" % (iPlayer, self._bonus_name_from_id(iBonus)))
								bPlaced = True
								break

						if not bPlaced:
							pTarget.setBonusType(shuffledBonusIDs[0])
							self._debug_sign(pTarget, "THem fallback BFC P%d %s" % (iPlayer, self._bonus_name_from_id(shuffledBonusIDs[0])))

	def _place_bonus_copies(self, region_plots, iBonus, iCopies, regionName, bonusName, iPlayerCount):
		if iCopies < 1: iCopies = 1

		validPlots = self._valid_bonus_plots(region_plots, iBonus)
		validPlots = self._shuffle_list(validPlots, "Region Bonus Placement")

		placed = 0
		for pPlot in validPlots:
			if placed >= iCopies: break
			pPlot.setBonusType(iBonus)
			self._debug_sign(pPlot, "THem added " + bonusName + " in " + regionName + " P" + str(iPlayerCount))
			placed += 1

		if placed < iCopies:
			print "THem using relaxed placement for %s in %s, valid plots exhausted" % (bonusName, regionName)
			relaxedPlots = self._fallback_bonus_plots(region_plots, iBonus, True)
			relaxedPlots = self._shuffle_list(relaxedPlots, "Relaxed Region Bonus Placement")
			for pPlot in relaxedPlots:
				if placed >= iCopies: break
				pPlot.setBonusType(iBonus)
				self._debug_sign(pPlot, "THem relaxed " + bonusName + " in " + regionName + " P" + str(iPlayerCount))
				placed += 1

		if placed < iCopies:
			print "THem using last-ditch placement for %s in %s, relaxed plots exhausted" % (bonusName, regionName)
			fallbackPlots = self._fallback_bonus_plots(region_plots, iBonus, False)
			fallbackPlots = self._shuffle_list(fallbackPlots, "Last Ditch Region Bonus Placement")
			for pPlot in fallbackPlots:
				if placed >= iCopies: break
				pPlot.setBonusType(iBonus)
				self._debug_sign(pPlot, "THem fallback " + bonusName + " in " + regionName + " P" + str(iPlayerCount))
				placed += 1

		return placed

	def _wipe_bonus_types_in_plots(self, region_plots, bonusIDs, regionName):
		removeLookup = {}
		for iBonus in bonusIDs:
			removeLookup[iBonus] = 1

		iRemoved = 0
		for pPlot in region_plots:
			iBonus = pPlot.getBonusType(-1)
			if removeLookup.has_key(iBonus):
				self._debug_sign(pPlot, "THem removed " + self._bonus_name_from_id(iBonus) + " in " + regionName)
				pPlot.setBonusType(-1)
				iRemoved += 1

		if iRemoved > 0:
			print "THem wiped %d listed bonuses in %s" % (iRemoved, regionName)
		return iRemoved

	def place_balanced_team_resource(self, iTeam, bonusNames, iTargetCount, iCopies, bPlaceNear=False, radius=5):
		bonusIDs = self._bonus_ids_from_names(bonusNames)
		regionName = "team " + str(iTeam)
		wipeRegionName = regionName

		wipe_plots = self._get_team_region_plots(iTeam)
		self._wipe_bonus_types_in_plots(wipe_plots, bonusIDs, wipeRegionName)

		if bPlaceNear:
			region_plots = self._get_team_start_radius_plots(iTeam, radius)
			regionName = regionName + " near starts"
		else:
			bWaterGroup = False
			for iBonus in bonusIDs:
				if self._bonus_is_water(iBonus):
					bWaterGroup = True
					break
			if bWaterGroup:
				region_plots = self._get_adjacent_water_plots(wipe_plots)
			else:
				region_plots = wipe_plots

		iPlayerCount = self._get_player_count_for_team(iTeam)

		if len(region_plots) == 0:
			print "THem balance found no plots for %s" % regionName
			return 0

		bonusIDs = self._shuffle_list(bonusIDs, "THem Region Bonus Types")
		iNeeded = iTargetCount
		if iNeeded > len(bonusIDs): iNeeded = len(bonusIDs)

		iAttempted = 0
		for i in range(iNeeded):
			iBonus = bonusIDs[i]
			self._place_bonus_copies(region_plots, iBonus, iCopies, regionName, self._bonus_name_from_id(iBonus), iPlayerCount)
			iAttempted += 1

		return iAttempted

	def balance_bonus_types_in_continent(self, region, bonusNames, iTargetCount, iCopies):
		regionName = str(region)
		bonusIDs = self._bonus_ids_from_names(bonusNames)
		iPlayerCount = self._get_player_count_for_region(region)
		region_plots = self._get_region_plots(region)
		if len(region_plots) == 0:
			print "THem balance found no plots for region %s" % regionName
			return 0
		present = self._present_bonus_types(region_plots, bonusIDs)
		iPresent = len(present)

		if iPresent < iTargetCount:
			presentLookup = {}
			for iBonus in present:
				presentLookup[iBonus] = 1

			missing = []
			for iBonus in bonusIDs:
				if not presentLookup.has_key(iBonus):
					missing.append(iBonus)

			missing = self._shuffle_list(missing, "Region Bonus Missing Types")
			iNeeded = iTargetCount - iPresent

			for i in range(iNeeded):
				if i >= len(missing): break
				self.add_bonus_types_to_continent(region, [self._bonus_name_from_id(missing[i])], iCopies)

			present = self._present_bonus_types(region_plots, bonusIDs)
			return len(present)

		if iPresent > iTargetCount:
			excess = self._shuffle_list(present, "Region Bonus Excess Types")
			iRemoveCount = iPresent - iTargetCount
			removeLookup = {}
			for i in range(iRemoveCount):
				removeLookup[excess[i]] = 1

			for pPlot in region_plots:
				iBonus = pPlot.getBonusType(-1)
				if removeLookup.has_key(iBonus):
					self._debug_sign(pPlot, "THem removed " + self._bonus_name_from_id(iBonus) + " in " + regionName)
					pPlot.setBonusType(-1)

			present = self._present_bonus_types(region_plots, bonusIDs)
			return len(present)

		return iPresent

	def add_bonus_types_to_continent(self, region, bonusNames, iQuantity):
		if iQuantity <= 0:
			return 0

		regionName = str(region)
		bonusIDs = self._bonus_ids_from_names(bonusNames)
		placed = 0
		bonusQueue = self._shuffle_list(bonusIDs, "Region Add Bonus Types")
		for i in range(iQuantity):
			if len(bonusQueue) == 0: break
			iBonus = bonusQueue[i % len(bonusQueue)]
			iPlayerCount = self._get_player_count_for_region(region)
			region_plots = self._get_region_plots_for_bonus(region, iBonus)
			if len(region_plots) == 0:
				print "THem add bonuses found no plots for %s in region %s" % (self._bonus_name_from_id(iBonus), regionName)
				continue
			placed += self._place_bonus_copies(region_plots, iBonus, 1, regionName, self._bonus_name_from_id(iBonus), iPlayerCount)

		return placed

	def place_resource_near_team_member(self, bonus_name):
		iBonus = self._bonus_id(bonus_name)

		teamStartPlots = {}
		teamSizes = {}
		for iPlayer in range(self.gc.getMAX_CIV_PLAYERS()):
			pPlayer = self.gc.getPlayer(iPlayer)
			if pPlayer.isEverAlive():
				pStartPlot = pPlayer.getStartingPlot()
				if pStartPlot is None: continue
				if pStartPlot.isNone(): continue

				iTeam = pPlayer.getTeam()
				if not teamStartPlots.has_key(iTeam):
					teamStartPlots[iTeam] = []
					teamSizes[iTeam] = 0
				teamStartPlots[iTeam].append((pStartPlot.getX(), pStartPlot.getY()))
				teamSizes[iTeam] += 1

		sortedTeams = teamStartPlots.keys()
		sortedTeams.sort()

		for iTeam in sortedTeams:
			memberPlots = teamStartPlots[iTeam]
			if len(memberPlots) == 0: continue

			count = teamSizes[iTeam] / 2
			if count < 1: count = 1

			shuffledPlots = []
			for p in memberPlots:
				shuffledPlots.append(p)

			for i in range(len(shuffledPlots)):
				j = self.dice.get(len(shuffledPlots), "Member Shuffle")
				temp = shuffledPlots[i]
				shuffledPlots[i] = shuffledPlots[j]
				shuffledPlots[j] = temp

			for i in range(count):
				originCoords = shuffledPlots[i % len(shuffledPlots)]
				originX, originY = originCoords

				bestPlot = None
				bestValue = -1

				for dx in range(-6, 7):
					for dy in range(-6, 7):
						dist = plotDistance(originX, originY, originX + dx, originY + dy)
						if dist >= 3 and dist <= 5:
							pPlot = self.map.plot(originX + dx, originY + dy)

							if pPlot.isNone(): continue
							if pPlot.isWater() or pPlot.isPeak(): continue
							if pPlot.getBonusType(-1) != -1: continue
							if pPlot.isStartingPlot(): continue

							val = 0
							if pPlot.canHaveBonus(iBonus, True):
								val = 100 + self.dice.get(100, "Resource Randomizer")
							else:
								val = 10 + self.dice.get(50, "Resource Randomizer")

							if val > bestValue:
								bestValue = val
								bestPlot = pPlot

				if bestPlot is not None:
					bestPlot.setBonusType(iBonus)
					if not bestPlot.canHaveBonus(iBonus, False):
						bestPlot.setFeatureType(FeatureTypes.NO_FEATURE, -1)

def normalizeAddExtras():
	gc = CyGlobalContext()
	map = CyMap()
	dice = gc.getGame().getMapRand()
	map.recalculateAreas()
	rm = ResourceManager(map, gc, dice)

	iMapFoodOption = map.getCustomMapOption(2)
	iStartFoodOption = map.getCustomMapOption(3)
	iStartStrategicOption = map.getCustomMapOption(4)
	bCustomResources = map.getCustomMapOption(5)
	
	LandFoodBonus = ["BONUS_WHEAT", "BONUS_RICE", "BONUS_CORN", "BONUS_COW", "BONUS_SHEEP", "BONUS_PIG", "BONUS_DEER", "BONUS_BANANA"]
	StartLandFoodBonus = ["BONUS_WHEAT", "BONUS_RICE", "BONUS_CORN", "BONUS_COW", "BONUS_SHEEP", "BONUS_PIG"]
	QuarryBonuses = ["BONUS_STONE", "BONUS_MARBLE"]
	# Unused for now
	Strategics = ["BONUS_IRON", "BONUS_COPPER", "BONUS_HORSE"]
	LateStrategics = ["BONUS_COAL", "BONUS_URANIUM", "BONUS_ALUMINUM", "BONUS_OIL"]
	PreciousMetals = ["BONUS_GOLD", "BONUS_SILVER", "BONUS_GEMS"]
	EarlyHappiness = ["BONUS_FUR", "BONUS_WINE"]
	CalendarBonus = ["BONUS_SPICES", "BONUS_SUGAR", "BONUS_DYE", "BONUS_INCENSE", "BONUS_SILK"]
	WaterBonus = ["BONUS_FISH", "BONUS_CRAB", "BONUS_CRAB", "BONUS_WHALE"]

	if iMapFoodOption != 0:
		print "PY: ResourceManager ensuring mapwide land food bonuses..."
		rm.ensure_bonus_per_grid(LandFoodBonus, iMapFoodOption+3)
	if iStartFoodOption > 0:
		print "PY: ResourceManager ensuring starting plot food bonuses..."
		rm.place_bonus_in_BFC(StartLandFoodBonus, iStartFoodOption, True)
	if iStartStrategicOption == 1:
		print "PY: ResourceManager ensuring starting plot strategic bonuses (Copper only)..."
		rm.place_bonus_in_BFC(["BONUS_COPPER"], 1, True)
	elif iStartStrategicOption == 2:
		print "PY: ResourceManager ensuring starting plot strategic bonuses (All three)..."
		rm.place_bonus_in_BFC(["BONUS_COPPER"], 1, True)
		rm.place_bonus_in_radius(["BONUS_IRON","BONUS_HORSE"], 2, 1, 4)

	if bCustomResources:
		print "PY: Custom Resources..."
		rm.swap_resources("BONUS_IVORY", None)
		rm.place_bonus_in_radius(QuarryBonuses, 2, 1, 6)
	else: # Default placer
		CyPythonMgr().allowDefaultImpl()
