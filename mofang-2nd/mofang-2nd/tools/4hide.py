class hide4CUBE:
    def translate_camshot(self,k_list):
        #位置转换
        #U R F D L B
        #0 9 18 27 36 45
        #1->U R|| L F|| D B
        #2->U R|| D F|| L B
        #3->U R|| F D|| L B
        #full lenth:6*9=54        
        k_list[0][9:18],k_list[2][0:9]=k_list[2][0:9],k_list[0][9:18]
        k_list[3][0:9],k_list[1][0:9]=k_list[1][0:9],k_list[3][0:9]
        k_list[1][0:9],k_list[2][0:9]=k_list[2][0:9],k_list[1][0:9]
        
        #MIDDLE COLOR MEANS THE COLOR "6"
        #4 13 22 31 40 49
        colorsets=[]
        colorsets.append(k_list[0][4])
        colorsets.append(k_list[0][13])
        colorsets.append(k_list[1][4])
        colorsets.append(k_list[1][13])
        colorsets.append(k_list[2][4])
        colorsets.append(k_list[3][4])

        #lose color:R6 R8 L4 L8
        #OPPOSITE COLOR 
        #R6->B4 R8->D6 
        #L4->D4 

        #if middle color has common color -> scan failed
        b=set(colorsets)
        if(len(colorsets)!= len(b)):
            return -1


        #COLOR -> URFDLB EXCHANGE
        lst=[]
        for i in range(len(k_list)):
            for j in range(len(k_list[i])):
                kk=k_list[i][j]
                if(kk==colorsets[0]):
                    lst.append('U') 
                if(kk==colorsets[2]):
                    lst.append('F')    
                if(kk==colorsets[1]):
                    lst.append('R')
                if(kk==colorsets[4]):
                    lst.append('L') 
                if(kk==colorsets[3]):
                    lst.append('D')
                if(kk==colorsets[5]):
                    lst.append('B')
        if(lst.count('U')!=9 or lst.count('F')!=9 or lst.count('R')!=9 or lst.count('L')!=9  or lst.count('D')!=9 or lst.count('B')!=9 ):
            return -1
        lsts="".join(lst)
        return lsts  