import random
main_condition=bool(True if input("Do you want to play a game?\nY->YES\nN->NO\n").lower()=='y' else False)
while main_condition:
     difficulty=input('Choose difficulty level:\nE->EASY\nM->MEDIUM\nH->HARD\n')
     if difficulty.lower()=='h':
          number=random.randint(1,1000)
          attemps=5
          print(f'Number lies between 0 and 1000\nYou have {attemps} attemps')
          while attemps>0:
               guess=int(input("Enter the guessed number: "))
               if guess==number:
                    print("You guessed the number correctly!")
                    main_condition=bool("True" if input("Do you want to play again?\nY->YES\nN->NO\n").lower()=='y' else "False")
                    break
               else:
                    print("Wrong guess!")
                    if number>guess:
                         print("The number is greater than",guess)
                    else:
                         print(f'The number is less than {guess}')
                    attemps-=1
                    continue
          if attemps==0:
               print("Better luck next time!")
               print("The number was: ",number)
               main_condition="True" if input("Do you want to play again?\nY->YES\nN->NO\n").lower()=='y' else "False"
     elif difficulty.lower()=='m':
          number=random.randint(1,100)
          attemps=10
          print(f'Number lies between 0 and 100\nYou have {attemps} attemps')
          while attemps>0:
               guess==int(input("Enter the guessed number:"))
               if guess==number:
                    print("you guessed the number correctly")
                    main_condition=bool("True" if input("Do you want to play again?\nY->YES\nN->NO\n").lower()=='y' else "False")
                    break
               else:
                    if number>guess:
                         print("The number is greater than",guess)
                    else:
                         print(f'The number is less than {guess}')
                    attemps-=1
                    print('Wrong guess!')
                    continue
          if attemps==0:
               print("Better luck next time!")
               print("The number was: ",number)
               main_condition=bool("True" if input("Do you want to play again?\nY->YES\nN->NO\n").lower()=='y' else "False")
     elif difficulty.lower()=='e':
          number=random.randint(1,10)
          print(f'Number lies between 0 and 10')
          while True:
               guess=int(input(f'Guess the number:'))
               if guess==number:
                    print("You have guessed the number correctly\nYou have unlimited attemps")
                    main_condition=bool("True" if input("Do you want to play again?\nY->YES\nN->NO\n").lower()=='y' else "False")
                    break
               else:
                    if number>guess:
                         print("The number is greater than",guess)
                    else:
                         print(f'The number is less than {guess}')
                    print("wrong guess!")
                    continue 
