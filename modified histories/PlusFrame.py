from tkinter import *

class PlusFrame(Frame):
    def __init__(self,master,bindScroll=False):
        Frame.__init__(self,master)
        if bindScroll == True:
            self.bindScroll()
            
        self.grid()

    def bindScroll(self):
        self.onScroll = lambda x:None
        self.bind_all("<MouseWheel>", self.scrollHandler)
        super().bind_all("<MouseWheel>", self.scrollHandler)
        
    def center(self):
        self.update_idletasks()
        w = self.winfo_screenwidth()
        h = self.winfo_screenheight()
        size = tuple(
            int(a) for a in self.master.geometry()
            .split('+')[0].split('x')
            )
        x = w/2 - size[0]/2
        y = h/2 - size[1]/2
        self.master.geometry("+%d+%d"%(x,y))

    def addTag(self,widget,tagName):
        tags = widget.bindtags()
        assert(tagName not in tags)
        widget.bindtags(tags+(tagName,))

    def scrollHandler(self,event,*args,**kwargs):
        #print(type(self).__name__)
        #print(self.onScroll)
        self.onScroll(event,*args,**kwargs)

    def grid(self,*args,**kwargs):
        super().grid(*args,**kwargs)

    def pack(self,*args,**kwargs):
        super().pack(*args,**kwargs)

    def makeTestFrame(self):
        test = Toplevel(self)
        test.withdraw()
        return(test)

if __name__ == '__main__':
    root = Tk()
    root = PlusFrame(root)
    root.mainloop()
