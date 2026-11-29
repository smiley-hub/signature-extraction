
def run_sta(sequences, area_names):
    """Return a trending label sequence from recording -> [region, duration] pairs."""
    if not sequences:
        raise ValueError("Provide at least one recording for STA.")

    # First pass: number visits and retain significant area instances.
    numbered_sequences = {}
    for recording_name, sequence in sequences.items():
        if not sequence:
            raise ValueError(f"Recording {recording_name} has no region-duration pairs.")
        for region, duration in sequence:
            if region not in area_names:
                raise ValueError(f"Unknown region: {region}")
            if duration < 0:
                raise ValueError("Durations cannot be negative.")
        numbered_sequences[recording_name] = getNumberedSequence(sequence, area_names)

    threshold = calculateImportanceThreshold(numbered_sequences)
    important_areas = updateAoIsFlag(
        getNumberDurationOfAoIs(numbered_sequences), threshold
    )
    filtered_sequences = removeInsignificantAoIs(numbered_sequences, important_areas)

    # Second pass: score and order the retained area instances.
    areas = getExistingAoIList(filtered_sequences)
    scored_sequences = calculateNumberDurationOfFixationsAndNSV(filtered_sequences)
    areas = calculateTotalNumberDurationofFixationsandNSV(areas, scored_sequences)
    final_areas = getValueableAoIs(areas)
    final_areas.sort(key=lambda area: (area[4], area[3], area[2]), reverse=True)

    # Keep whole labels (including "10", "11", "12") when removing repeats.
    trending_path = []
    for area in final_areas:
        region = area[0]
        if not trending_path or trending_path[-1] != region:
            trending_path.append(region)

    return trending_path


def getNumberedSequence (Sequence, AoINames):
    numberedSequence = []
    numberedSequence.append([Sequence[0][0], 1, Sequence[0][1]])
    
    for y in range (1, len(Sequence)):
        if Sequence[y][0] == Sequence[y-1][0]:
            numberedSequence.append([Sequence[y][0], numberedSequence[len(numberedSequence)-1][1], Sequence[y][1]] )
        else:
            numberedSequence.append([Sequence[y][0], getSequenceNumber(Sequence[0:y], Sequence[y][0]), Sequence[y][1]])
            
    AoIList = getExistingAoIListForSequence(numberedSequence)
    newSequence = []

    myList = []
    myDictionary = {}
    replacementList = []

    for x in range (0, len (AoIList)):
        totalDuration = 0
        for y in range (0, len(numberedSequence)):
            if numberedSequence[y][0:2] == AoIList[x]:
                totalDuration = totalDuration + int (numberedSequence[y][2])
        myList.append([AoIList[x], totalDuration])

    for x in range (0, len (AoINames)):
        myAoIList = [w for w in myList if w[0][0] == AoINames[x]]
        myAoIList.sort( key=lambda x: x[1])
        myAoIList.reverse()
        if len (myAoIList) > 0:
            myDictionary [AoINames[x]] = myAoIList
        
    for AoI in AoIList:
        index = [w[0] for w in myDictionary[AoI[0]]].index(AoI)
        replacementList.append ([AoI, [AoI[0], (index + 1)]])

    for x in range (0, len(numberedSequence)):
        myReplacementList = [w[0] for w in replacementList]
        index = myReplacementList.index(numberedSequence[x][0:2])
        newSequence.append([replacementList[index][1][0]] + [replacementList[index][1][1]] + [numberedSequence[x][2]])
        
    return newSequence

def getSequenceNumber (Sequence, Item):
    abstractedSequence = getAbstractedSequence (Sequence)
    return abstractedSequence.count(Item) + 1

def getAbstractedSequence (Sequence):
    myAbstractedSequence = [Sequence[0][0]]
    for y in range (1, len (Sequence)):
        if myAbstractedSequence[len(myAbstractedSequence) - 1] != Sequence[y][0]:
            myAbstractedSequence.append(Sequence[y][0])
    return myAbstractedSequence
	
def getExistingAoIListForSequence (Sequence):
    AoIlist = []
    for x in range (0, len(Sequence)):
        try:
            AoIlist.index(Sequence[x][0:2])
        except:
            AoIlist.append(Sequence[x][0:2])
    return AoIlist

def calculateImportanceThreshold (mySequences):
    myAoICounter = getNumberDurationOfAoIs(mySequences)
    commonAoIs = []
    for myAoIdetail in myAoICounter:
        if myAoIdetail[3] == True:
            commonAoIs.append(myAoIdetail)

    if len (commonAoIs) == 0:
        raise ValueError("No shared area instances across the selected recordings.")
    
    minValueCounter = commonAoIs[0][1]
    for AoIdetails in commonAoIs:
        if minValueCounter > AoIdetails[1]:
            minValueCounter = AoIdetails[1]

    minValueDuration = commonAoIs[0][2]
    for AoIdetails in commonAoIs:
        if minValueDuration > AoIdetails[2]:
            minValueDuration = AoIdetails[2]
            
    return [minValueCounter, minValueDuration]

def getNumberDurationOfAoIs (Sequences):
    AoIs = getExistingAoIList(Sequences)
    AoIcount=[]
    for x in range (0, len(AoIs)):
        counter = 0
        duration = 0
        flagCounter = 0
        keys = list(Sequences.keys())
        for y in range (0, len(keys)):
            if [s[0:2] for s in Sequences[keys[y]]].count(AoIs[x]) > 0:
                counter = counter + [s[0:2] for s in Sequences[keys[y]]].count(AoIs[x])
                duration = duration + sum ([int(w[2]) for w in Sequences[keys[y]] if w[0:2] == AoIs[x]])
                flagCounter = flagCounter + 1

        if flagCounter == len (keys):
            AoIcount.append([AoIs[x], counter, duration, True])
        else:
            AoIcount.append([AoIs[x], counter, duration, False])
    return AoIcount

def updateAoIsFlag(AoIs, threshold):
    for AoI in AoIs:
        if AoI [1] >= threshold[0] and AoI [2] >= threshold[1]:
            AoI [3] = True        
    return AoIs

def removeInsignificantAoIs(Sequences, AoIList):
    significantAoIs = []
    for AoI in AoIList:
        if AoI [3] == True:
            significantAoIs.append(AoI[0])

    keys = list(Sequences.keys())
    for y in range (0 , len (keys)):
        temp = []
        for k in range (0, len(Sequences[keys[y]])):
            try:
                significantAoIs.index(Sequences[keys[y]][k][0:2])
                temp.append(Sequences[keys[y]][k])
            except:
                continue
        Sequences[keys[y]] = temp
    return Sequences

def getExistingAoIList (Sequences):
    AoIlist = []
    keys = list(Sequences.keys())
    for y in range (0, len(keys)):
        for x in range (0, len(Sequences[keys[y]])):
            try:
                AoIlist.index(Sequences[keys[y]][x][0:2])
            except:
                AoIlist.append(Sequences[keys[y]][x][0:2])
    return AoIlist
	
def calculateNumberDurationOfFixationsAndNSV(Sequences):
    keys = list(Sequences.keys())
    for x in range (0 , len (keys)):
        myAbstractedSequence = []
        myAbstractedSequence = [Sequences[keys[x]][0][0:2] + [1] + [int(Sequences[keys[x]][0][2])]]
        for y in range (1, len (Sequences[keys[x]])):
            if myAbstractedSequence[len(myAbstractedSequence) - 1][0:2] != Sequences[keys[x]][y][0:2]:
                myAbstractedSequence.append(Sequences[keys[x]][y][0:2] + [1] + [int(Sequences[keys[x]][y][2])])
            else:
                myAbstractedSequence[len(myAbstractedSequence) - 1][2] = myAbstractedSequence[len(myAbstractedSequence) - 1][2] + 1
                myAbstractedSequence[len(myAbstractedSequence) - 1][3] = myAbstractedSequence[len(myAbstractedSequence) - 1][3] + int (Sequences[keys[x]][y][2])

        Sequences[keys[x]] = myAbstractedSequence
    
    keys = list(Sequences.keys())
    for x in range (0 , len (keys)):
         for y in range (0, len (Sequences[keys[x]])):
             if len (Sequences[keys[x]]) < 2:
                 value = 0
             else:
                 value = 0.9 / (len (Sequences[keys[x]]) - 1)
             NSV = 1 - round(y,2) * value
             Sequences[keys[x]][y] = Sequences[keys[x]][y] + [NSV]
    return Sequences

def calculateTotalNumberDurationofFixationsandNSV(AoIList, Sequences):
    for x in range (0, len(AoIList)):
        duration = 0
        counter = 0
        totalNSV = 0

        flag = 0
        keys = list(Sequences.keys())
        for y in range (0 , len (keys)):
             for k in range (0, len (Sequences[keys[y]])):
                 if Sequences[keys[y]][k][0:2] == AoIList[x]:
                     counter = counter + Sequences[keys[y]][k][2]
                     duration = duration + Sequences[keys[y]][k][3]
                     totalNSV = totalNSV + Sequences[keys[y]][k][4]
                     flag = flag + 1
        if flag == len (Sequences):
            AoIList[x] = AoIList[x] + [counter] + [duration]  + [totalNSV] + [True]
        else:
            AoIList[x] = AoIList[x] + [counter] + [duration] + [totalNSV] + [False]

    return AoIList

def getValueableAoIs (AoIList):
    commonAoIs = []
    valuableAoIs = []
    for myAoIdetail in AoIList:
        if myAoIdetail[5] == True:
            commonAoIs.append(myAoIdetail)
            
    minValue = commonAoIs[0][4]
    for AoIdetails in commonAoIs:
        if minValue > AoIdetails[4]:
            minValue = AoIdetails[4]
            
    for myAoIdetail in AoIList:
        if myAoIdetail [4] >= minValue:
            valuableAoIs.append(myAoIdetail)

    return valuableAoIs
	
