from PIL import Image, ImageDraw
import time

def makeImage(seconds, width=10, height=360, fill='red'):
    #print(seconds,width,height,fill)
    im = Image.new('RGB', (width, height), fill) 
    draw = ImageDraw.Draw(im)
    # (x1,y1, x2,y2)

    #print(width)
    cor = (
        2, 2, width-3,
        min(int(height*seconds/3600)+2, height-3)
        )
    draw.rectangle(cor, outline=fill, fill=fill)
    
    cor = (
        2, min(int(height*seconds/3600)+2, height-3),
        width-3, height-3
        )
    draw.rectangle(cor, outline='white', fill='white')
    
    return im

vertCache = {}

def makeVerticalImage(seconds, width=10, height=360, fill='red'):
    args = (seconds, width, height, fill)
    if args in vertCache: return vertCache[args]
    
    #print(seconds,width,height,fill)
    im = Image.new('RGB', (width, height), fill) 
    draw = ImageDraw.Draw(im)
    # (x1,y1, x2,y2)

    draw.rectangle(
        (1,2,width-3,height-3),
        outline='white', fill='white'
        )

    #draw complete vertical bars
    progress = int((width-4)*seconds/3600)
    cor = (1, 2, min(progress+1, width-3), height-3)
    draw.rectangle(cor, outline=fill, fill=fill)
    #print('A', cor)
    
    #draw single incomplete vertical bar
    secPerBar = 3600/(width-4)
    leftover = seconds-3600*(progress/(width-4))
    barPixels = (height-4)*(leftover/secPerBar)
    cor = (
        1, 2, min(progress+2, width-3), min(int(barPixels)+2, height-3)
        )
    #print('B', height-4, secPerBar)
    draw.rectangle(cor, outline=fill, fill=fill)
    #draw.rectangle(cor, outline=fill, fill=fill)

    vertCache[args] = im
    return im

def makeArc(seconds, width=10, height=360, fill='red'):
    #print(seconds,width,height,fill)
    minDimen = min(width,height)
    im = Image.new('RGB', (minDimen, minDimen), 'white') 
    draw = ImageDraw.Draw(im)
    # (x1,y1, x2,y2)

    angle = int(360*(seconds/3600))
    draw.pieslice((2,2,minDimen-2,minDimen-2), 0, angle, fill=fill)
    
    return im


def test():
    start = time.clock()
    

if __name__ == "__main__":
    makeVerticalImage(1412, 40, 28).show()
