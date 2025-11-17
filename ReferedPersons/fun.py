from ReferedPersons.models import ReferredPersons

def getGroupReferredobjects(groupid):
        groids = []
        grosdb = ReferredPersons.objects.filter(groupid=groupid).all()
        for grodb in grosdb:
                groids.append(
                        {
                                'id': grodb.id,
                                'name': grodb.name
                        }
                )
        return groids