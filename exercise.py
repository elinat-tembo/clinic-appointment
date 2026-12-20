#first = input("First: ")
#second = input("Second: ")
#sum = float(first) + float(second)

#print("Sum: " + str(sum))

weight = int(input("Weight: "))
unit = input("Weight in (K)g or (L)lbs: ")

if unit.upper() == "K":
    converted = weight / 0.45 #to pounds
    print("Weight in lbs: " + str(converted))
else:
    converted = weight * 0.45   #convert to kg
    print("weight in kgs: " + str(converted))